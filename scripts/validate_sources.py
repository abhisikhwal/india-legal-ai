"""
scripts/validate_sources.py  —  Deep source-reference validation (Phase 3C)
============================================================================

For every positive candidate in benchmark/candidates.jsonl:
  1. Checks source_document exists in corpus_manifest.csv.
  2. Queries the live vectorstore for chunks matching (act, section).
  3. Populates source_chunk_id and source_text_sha256 (null if text is empty).
  4. Classifies failure reasons: CHUNK_TEXT_EMPTY, SECTION_NOT_FOUND, etc.
  5. Sets provenance_status (valid / incomplete / invalid) per record.
  6. Performs lightweight semantic source validation.
  7. Sets semantic_status (supported / ambiguous / insufficient_evidence / …).
  8. Derives verification_status conservatively.
  9. Writes benchmark/benchmark_metadata.json with corpus fingerprint.

Phase 3C corrections:
  - source_text_sha256 is set to null for empty-text chunks (not SHA256("")).
    SHA256 of empty string is NOT evidence of source provenance.
  - provenance_status="incomplete" for chunks found but text empty (PDF is
    text-extractable; chunker structural issue, NOT scanned PDF).
  - provenance_status="invalid" only when source_document not in manifest OR
    section genuinely absent from vectorstore.
  - new fields: provenance_status, semantic_status, human_review_status are
    preserved if already set; human_review_status must remain "unreviewed".

Run:
  python scripts/validate_sources.py
  python scripts/validate_sources.py --dry-run   (report only, do not write)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

BENCHMARK_DIR   = ROOT / "benchmark"
CANDIDATES_PATH = BENCHMARK_DIR / "candidates.jsonl"
METADATA_PATH   = BENCHMARK_DIR / "benchmark_metadata.json"
MANIFEST_PATH   = ROOT / "data" / "corpus_manifest.csv"

# Empty-string SHA256 — must NEVER be stored as valid source evidence
SHA256_EMPTY = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"

# Chunk-fetch limit per act code (IPC has 1,655+ chunks)
FETCH_LIMIT = 5000


# ─── Vectorstore connection ───────────────────────────────────────────────────

def _get_collection():
    from legal_ai.ingestion.indexer import load_vectorstore
    return load_vectorstore()


# ─── Manifest loading ─────────────────────────────────────────────────────────

def _load_manifest() -> set[str]:
    """Return set of document filenames from the manifest (case-sensitive)."""
    import csv as _csv
    if not MANIFEST_PATH.exists():
        return set()
    docs: set[str] = set()
    with MANIFEST_PATH.open(encoding="utf-8", newline="") as fh:
        reader = _csv.DictReader(fh)
        for row in reader:
            fn = row.get("filename", "").strip()
            if fn:
                docs.add(fn)
    return docs


def _manifest_sha256() -> str:
    if not MANIFEST_PATH.exists():
        return "manifest_not_found"
    return hashlib.sha256(MANIFEST_PATH.read_bytes()).hexdigest()


# ─── Chunk lookup ─────────────────────────────────────────────────────────────

# Cache: act_code → {section → (chunk_id, text)}
_chunk_cache: dict[str, dict[str, tuple[str, str]]] = {}


def _fetch_act_chunks(coll, act_code: str) -> dict[str, tuple[str, str]]:
    """Return {section: (chunk_id, text)} for all chunks of an act."""
    if act_code in _chunk_cache:
        return _chunk_cache[act_code]

    try:
        r = coll.get(
            where={"code": {"$eq": act_code}},
            limit=FETCH_LIMIT,
            include=["documents", "metadatas"],
        )
    except Exception as exc:
        print(f"  [WARN] vectorstore query failed for {act_code}: {exc}")
        _chunk_cache[act_code] = {}
        return {}

    sections: dict[str, tuple[str, str]] = {}
    for cid, doc, meta in zip(r["ids"], r["documents"], r["metadatas"]):
        sec = str(meta.get("section", ""))
        if sec and sec not in sections:   # keep first match per section
            sections[sec] = (cid, doc)

    _chunk_cache[act_code] = sections
    return sections


def lookup_target(coll, act: str, section: str) -> tuple[str | None, str | None]:
    """Return (chunk_id, text) or (None, None) if not found."""
    chunks = _fetch_act_chunks(coll, act)
    result = chunks.get(section)
    if result:
        return result
    return None, None


# ─── Semantic source validation ───────────────────────────────────────────────

def _semantic_check(query: str, target: dict, source_basis: str, chunk_text: str) -> str:
    """
    Lightweight semantic consistency check.

    Returns one of: supported / ambiguous / insufficient_evidence /
                    wrong_target / review_required

    Heuristic structural check — cannot replace human review.
    Empty chunk_text is automatically classified as 'insufficient_evidence'
    (Phase 3C correction: previously returned INSUFFICIENT_SOURCE string;
    now returns schema-aligned value).
    """
    if not chunk_text or not chunk_text.strip():
        return "insufficient_evidence"

    q_lower     = query.lower()
    basis_lower = (source_basis or "").lower()
    text_lower  = chunk_text.lower()
    sec         = target.get("section", "")

    # Section reference appears in chunk text
    sec_in_text = sec.lower() in text_lower

    # Source basis is non-trivial
    has_basis = len(basis_lower) > 20

    # Any query keyword overlap with chunk text
    query_words = {w for w in q_lower.split() if len(w) > 4}
    text_words  = set(text_lower.split())
    overlap     = len(query_words & text_words)

    # Basis mentions this section
    basis_mentions_section = sec.lower() in basis_lower

    if not has_basis and overlap == 0:
        return "insufficient_evidence"
    if not sec_in_text and not basis_mentions_section and overlap < 2:
        return "review_required"
    if overlap >= 1 and has_basis:
        return "supported"
    if overlap >= 1:
        return "ambiguous"
    return "review_required"


# ─── Per-record provenance logic ──────────────────────────────────────────────

def _validate_record(
    rec: dict,
    manifest_files: set[str],
    coll,
    vs_ok: bool,
) -> dict[str, object]:
    """
    Validate all expected_targets for one record.

    Returns a dict of per-record stats and updated field values.
    Mutates target dicts in-place (source_chunk_id, source_text_sha256).
    """
    targets        = rec.get("expected_targets", [])
    query          = rec.get("query", "")
    source_basis   = rec.get("source_basis", "")

    failure_cats: list[str] = []      # per-target failure categories
    sem_results:  list[str] = []

    for t in targets:
        act     = t.get("act", "") or ""
        sec     = t.get("section", "") or ""
        src_doc = t.get("source_document", "") or ""

        # ── Manifest check ──────────────────────────────────────────────────
        if not src_doc or src_doc == "None":
            failure_cats.append("SOURCE_DOC_NOT_IN_CORPUS")
            continue

        if src_doc not in manifest_files:
            failure_cats.append("SOURCE_DOCUMENT_MISMATCH")
            continue

        if not vs_ok:
            # Cannot validate further without vectorstore
            sem_results.append("review_required")
            continue

        # ── Vectorstore lookup ──────────────────────────────────────────────
        chunk_id, text = lookup_target(coll, act, sec)

        if chunk_id is None:
            failure_cats.append("SECTION_NOT_FOUND_IN_VECTORSTORE")
            t["source_chunk_id"]    = None
            t["source_text_sha256"] = None
            continue

        # Section found in vectorstore
        if not text or not text.strip():
            # Chunk exists but text is empty — chunker structural issue.
            # The PDF IS text-extractable (corpus audit: 132/133 extractable).
            # This is NOT a scanned-PDF issue; it is a CHUNK_TEXT_EMPTY issue.
            failure_cats.append("CHUNK_TEXT_EMPTY")
            t["source_chunk_id"]    = chunk_id
            t["source_text_sha256"] = None   # Phase 3C: null — NOT sha256("") which is meaningless
        else:
            # Non-empty text — compute SHA256 of actual text
            sha = hashlib.sha256(text.encode("utf-8")).hexdigest()
            assert sha != SHA256_EMPTY, (
                f"SHA256 collision: got empty-string hash for non-empty text "
                f"(act={act}, sec={sec}, text_len={len(text)})"
            )
            t["source_chunk_id"]    = chunk_id
            t["source_text_sha256"] = sha

        # ── Semantic check ──────────────────────────────────────────────────
        sem = _semantic_check(query, t, source_basis, text or "")
        sem_results.append(sem)

    # ── Derive record-level provenance_status ────────────────────────────────
    if not failure_cats and not sem_results:
        # No failures, no semantic results (only happens for no-answer records)
        provenance_status = "valid"
    elif failure_cats:
        # Any target with SOURCE_DOC_NOT_IN_CORPUS / SOURCE_DOCUMENT_MISMATCH /
        # SECTION_NOT_FOUND_IN_VECTORSTORE → invalid
        invalid_cats = {"SOURCE_DOC_NOT_IN_CORPUS", "SOURCE_DOCUMENT_MISMATCH",
                        "SECTION_NOT_FOUND_IN_VECTORSTORE"}
        if any(c in invalid_cats for c in failure_cats):
            provenance_status = "invalid"
        elif all(c == "CHUNK_TEXT_EMPTY" for c in failure_cats):
            provenance_status = "incomplete"   # chunk exists, text empty (chunker issue)
        else:
            provenance_status = "invalid"
    else:
        # All targets found with text
        provenance_status = "valid"

    # ── Derive record-level semantic_status ──────────────────────────────────
    if not sem_results:
        semantic_status = "review_required"
    elif all(s == "supported" for s in sem_results):
        semantic_status = "supported"
    elif any(s == "wrong_target" for s in sem_results):
        semantic_status = "wrong_target"
    elif any(s == "insufficient_evidence" for s in sem_results):
        semantic_status = "insufficient_evidence"
    elif any(s == "ambiguous" for s in sem_results):
        semantic_status = "ambiguous"
    else:
        semantic_status = "review_required"

    # ── Derive verification_status conservatively ────────────────────────────
    # source_validated only when: all provenance valid + semantic evidence exists
    if (provenance_status == "valid"
            and semantic_status in ("supported", "ambiguous")
            and not failure_cats):
        verification_status = "source_validated"
    else:
        verification_status = "candidate"

    return {
        "provenance_status":   provenance_status,
        "semantic_status":     semantic_status,
        "verification_status": verification_status,
        "failure_cats":        failure_cats,
        "sem_results":         sem_results,
    }


# ─── Main audit ───────────────────────────────────────────────────────────────

def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.read_text("utf-8").splitlines() if l.strip()]


def validate(dry_run: bool = False) -> None:
    print(f"[INFO] Loading candidates from {CANDIDATES_PATH}")
    records = load_jsonl(CANDIDATES_PATH)
    manifest_files = _load_manifest()
    print(f"[INFO] Manifest: {len(manifest_files)} documents")

    print(f"[INFO] Connecting to vectorstore…")
    try:
        coll = _get_collection()
        vs_ok = True
        print(f"[INFO] Vectorstore connected: {coll.count()} chunks")
    except Exception as exc:
        print(f"[WARN] Vectorstore unavailable: {exc}. Skipping chunk lookups.")
        coll = None
        vs_ok = False

    # ── Aggregate stats ────────────────────────────────────────────────────────
    stats             = Counter()
    failure_cat_count = Counter()
    sem_count         = Counter()

    for rec in records:
        rid = rec["id"]

        # No-answer records have no source targets — provenance is inherently valid
        if not rec.get("answerable"):
            stats["no_answer"] += 1
            if not dry_run:
                rec["provenance_status"]   = "valid"
                rec["semantic_status"]     = "review_required"
                rec["human_review_status"] = "unreviewed"
                rec["verification_status"] = "candidate"
            continue

        result = _validate_record(rec, manifest_files, coll, vs_ok)

        for cat in result["failure_cats"]:
            failure_cat_count[cat] += 1
        for sem in result["sem_results"]:
            sem_count[sem] += 1

        pstatus = result["provenance_status"]
        sstatus = result["semantic_status"]
        vstatus = result["verification_status"]

        if pstatus == "valid":
            stats["provenance_valid"] += 1
        elif pstatus == "incomplete":
            stats["provenance_incomplete"] += 1
        else:
            stats["provenance_invalid"] += 1

        if vstatus == "source_validated":
            stats["source_validated"] += 1

        if not dry_run:
            rec["provenance_status"]   = pstatus
            rec["semantic_status"]     = sstatus
            rec["human_review_status"] = rec.get("human_review_status", "unreviewed")
            rec["verification_status"] = vstatus

    # ── Report ─────────────────────────────────────────────────────────────────
    print("\n" + "="*65)
    print("SOURCE VALIDATION REPORT  (Phase 3C)")
    print("="*65)
    total_ans = len(records) - stats["no_answer"]
    print(f"  Total candidates:          {len(records)}")
    print(f"  No-answer (skipped):       {stats['no_answer']}")
    print(f"  Answerable validated:      {total_ans}")
    print()
    print("  Provenance status:")
    print(f"    valid      (full text)   {stats['provenance_valid']}")
    print(f"    incomplete (empty text)  {stats['provenance_incomplete']}")
    print(f"    invalid    (not found)   {stats['provenance_invalid']}")
    print()
    print("  Failure categories (per target, answerable records):")
    for cat, n in sorted(failure_cat_count.items(), key=lambda x: -x[1]):
        print(f"    {cat:<45} {n:>3}")
    print()
    print("  Semantic status (per target):")
    for s in ("supported", "ambiguous", "review_required",
              "insufficient_evidence", "wrong_target"):
        print(f"    {s:<30} {sem_count[s]:>3}")
    print()
    print(f"  Source-validated records:  {stats['source_validated']}")
    print()
    print("  ROOT CAUSE NOTE:")
    print("    CHUNK_TEXT_EMPTY = the PDF IS text-extractable (132/133 docs).")
    print("    The chunker creates a section record but the text field is empty")
    print("    (e.g., CrPC has 1,037/2,564 empty-text chunks from heading-only")
    print("    sections or formatting issues). This is NOT a scanned-PDF issue.")
    print()

    if not dry_run:
        CANDIDATES_PATH.write_text(
            "\n".join(json.dumps(r, ensure_ascii=False) for r in records) + "\n",
            encoding="utf-8",
        )
        print(f"[OK] Updated candidates → {CANDIDATES_PATH}")

    # ── Benchmark metadata ─────────────────────────────────────────────────────
    metadata = {
        "benchmark_version":          "v0.1-candidate",
        "schema_version":             "3C",
        "candidate_generator_method": "scripts/build_candidates.py (Phase 3C)",
        "candidate_generator_date":   datetime.now(timezone.utc).isoformat(),
        "corpus_manifest_sha256":     _manifest_sha256(),
        "candidate_count":            len(records),
        "answerable_count":           len(records) - stats["no_answer"],
        "no_answer_count":            stats["no_answer"],
        "provenance_valid_count":     int(stats["provenance_valid"]),
        "provenance_incomplete_count": int(stats["provenance_incomplete"]),
        "provenance_invalid_count":   int(stats["provenance_invalid"]),
        "source_validated_count":     int(stats["source_validated"]),
        "failure_categories":         dict(failure_cat_count),
        "notes": (
            "verification_status='source_validated' means structural provenance "
            "(act+section in vectorstore with non-empty text, source_document in manifest) "
            "has been confirmed AND lightweight semantic check passed. "
            "It does NOT constitute human verification of query-ground-truth alignment. "
            "human_verified must only be set after explicit human review via review_queue.csv. "
            "CHUNK_TEXT_EMPTY is a chunker structural issue (NOT scanned PDFs). "
            "source_text_sha256=null means no text was available; "
            "SHA256 of empty string is never stored."
        ),
    }
    if not dry_run:
        METADATA_PATH.write_text(json.dumps(metadata, indent=2, ensure_ascii=False),
                                  encoding="utf-8")
        print(f"[OK] Benchmark metadata → {METADATA_PATH}")
    else:
        print("\n[DRY-RUN] No files written.")
        print(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Validate benchmark source references")
    parser.add_argument("--dry-run", action="store_true",
                        help="Report only; do not write files")
    args = parser.parse_args()
    validate(dry_run=args.dry_run)
