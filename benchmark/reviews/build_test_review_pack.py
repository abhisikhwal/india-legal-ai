"""
Generate held-out test review pack (source/label review only).
Does NOT run retrieval against the test set.
Does NOT modify candidates.jsonl or human_review_status.
"""
from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]  # repo root (script lives in benchmark/reviews/)
sys.path.insert(0, str(ROOT / "src"))

from legal_ai.config import CORPUS_DIR
from legal_ai.ingestion.chunker import chunk_pdf

CANDIDATES = ROOT / "benchmark" / "candidates.jsonl"
MANIFEST = ROOT / "data" / "corpus_manifest.csv"
OUT_CSV = ROOT / "benchmark" / "reviews" / "test_review_pack.csv"
OUT_MD = ROOT / "benchmark" / "reviews" / "test_review_pack.md"

EXCERPT_MIN = 250
EXCERPT_MAX = 500


def load_candidates() -> list[dict]:
    rows = []
    for line in CANDIDATES.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def load_manifest_docs() -> set[str]:
    docs: set[str] = set()
    if not MANIFEST.exists():
        return docs
    with MANIFEST.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            # tolerate either source_document or filename column
            for key in ("source_document", "filename", "file", "pdf"):
                if row.get(key):
                    docs.add(row[key].strip().lower())
            if row.get("act_code"):
                docs.add(row["act_code"].strip().lower())
    return docs


def build_chunk_index() -> dict[str, dict]:
    """Map source_chunk_id -> chunk dict (title, text, code, section)."""
    index: dict[str, dict] = {}
    for pdf in sorted(CORPUS_DIR.glob("*.pdf")):
        for chunk in chunk_pdf(pdf):
            index[chunk["id"]] = chunk
    return index


def make_excerpt(text: str) -> str:
    text = re.sub(r"\s+", " ", (text or "")).strip()
    if not text:
        return ""
    if len(text) <= EXCERPT_MAX:
        return text
    # Prefer cutting at sentence/clause boundary near 400 chars
    cut = EXCERPT_MAX
    window = text[:EXCERPT_MAX]
    for sep in (". ", "; ", "—", "–", ", "):
        idx = window.rfind(sep)
        if idx >= EXCERPT_MIN:
            cut = idx + (1 if sep == ". " else len(sep.rstrip()))
            break
    excerpt = text[:cut].rstrip()
    if len(text) > cut:
        excerpt += "…"
    return excerpt


def no_answer_evidence(rec: dict, manifest_docs: set[str]) -> tuple[str, str]:
    """Return (reason, corpus_presence_evidence)."""
    basis = (rec.get("source_basis") or "").strip()
    notes = (rec.get("notes") or "").strip()
    reason = basis or notes or "Believed unanswerable from current indexed corpus."

    # Extract named Act if present in basis/notes
    named = re.findall(
        r"([A-Z][A-Za-z0-9 ,()\-]{4,80}?Act(?:\s+\d{4})?)",
        basis + " " + notes,
    )
    evidence_parts = []
    if named:
        for act_name in named[:3]:
            # crude presence check against manifest act_codes / filenames
            token = re.sub(r"[^a-z0-9]+", "_", act_name.lower()).strip("_")
            present = any(token[:20] in d or act_name.lower() in d for d in manifest_docs)
            if present:
                evidence_parts.append(
                    f"Named instrument '{act_name}' — possible related string found in manifest "
                    f"(reviewer should confirm whether it answers this query)."
                )
            else:
                evidence_parts.append(
                    f"Named instrument '{act_name}' — no matching entry found in corpus_manifest "
                    f"(central corpus scope)."
                )
    else:
        evidence_parts.append(
            "No specific Act name parsed; treat as outside current central corpus indexing scope "
            "per source_basis/notes."
        )

    if "state" in (basis + notes).lower():
        evidence_parts.append("Notes indicate state-law / outside central corpus scope.")
    if "regulatory" in (basis + notes).lower() or "regulation" in (basis + notes).lower():
        evidence_parts.append("Notes indicate regulatory instrument outside corpus scope.")

    return reason, " | ".join(evidence_parts)


def validate(
    test_recs: list[dict],
    all_recs: list[dict],
    chunk_index: dict[str, dict],
    insufficient: list[str],
) -> list[str]:
    errors: list[str] = []
    if len(test_recs) != 65:
        errors.append(f"Expected 65 test records, got {len(test_recs)}")
    ans = [r for r in test_recs if r.get("answerable")]
    noa = [r for r in test_recs if not r.get("answerable")]
    if len(ans) != 60:
        errors.append(f"Expected 60 answerable, got {len(ans)}")
    if len(noa) != 5:
        errors.append(f"Expected 5 no-answer, got {len(noa)}")

    if any(r.get("split") != "test" for r in test_recs):
        errors.append("Non-test split found in review pack source set")

    test_groups = {r["group_id"] for r in test_recs}
    dev_groups = {r["group_id"] for r in all_recs if r.get("split") == "dev"}
    overlap = test_groups & dev_groups
    if overlap:
        errors.append(f"Group overlap with dev: {sorted(overlap)[:10]}")

    for r in ans:
        for t in r.get("expected_targets") or []:
            cid = t.get("source_chunk_id")
            chunk = chunk_index.get(cid or "")
            if not chunk:
                errors.append(f"{r['id']}: missing chunk {cid}")
                continue
            if chunk.get("code") != t.get("act") or str(chunk.get("section")) != str(t.get("section")):
                errors.append(
                    f"{r['id']}: Act/Section mismatch "
                    f"target=({t.get('act')},{t.get('section')}) "
                    f"chunk=({chunk.get('code')},{chunk.get('section')})"
                )
            if not (chunk.get("text") or "").strip():
                errors.append(f"{r['id']}: empty source text for {cid}")
                insufficient.append(r["id"])

    return errors


def main() -> None:
    print("Loading candidates…")
    all_recs = load_candidates()
    test_recs = sorted(
        [r for r in all_recs if r.get("split") == "test"],
        key=lambda r: (0 if r.get("answerable") else 1, r["id"]),
    )
    print(f"  test={len(test_recs)}")

    print("Building chunk index from PDFs (no retrieval)…")
    chunk_index = build_chunk_index()
    print(f"  indexed chunks={len(chunk_index)}")

    manifest_docs = load_manifest_docs()
    insufficient: list[str] = []

    # ── CSV ────────────────────────────────────────────────────────────────
    fieldnames = [
        "id",
        "answerable",
        "query",
        "expected_intent",
        "router_prediction",
        "task_type",
        "difficulty",
        "legal_domain",
        "group_id",
        "n_targets",
        "target_index",
        "expected_act",
        "expected_section",
        "source_document",
        "section_title",
        "source_excerpt",
        "source_text_sha256",
        "source_chunk_id",
        "no_answer_reason",
        "corpus_presence_evidence",
        "review_decision",
        "review_notes",
        "reviewed_by",
    ]

    csv_rows: list[dict] = []
    md_sections: list[str] = []

    md_sections.append("# Held-out Test Review Pack\n")
    md_sections.append(
        "Source/label review only for the **65 proposed held-out test records**.\n\n"
        "- Do **not** use this pack to tune retrieval.\n"
        "- Do **not** run the retriever against these queries for review.\n"
        "- Leave `review_decision` / `review_notes` / `reviewed_by` blank until human review.\n"
        "- Do **not** auto-set `human_verified`.\n\n"
        f"Counts: **{sum(1 for r in test_recs if r.get('answerable'))} answerable**, "
        f"**{sum(1 for r in test_recs if not r.get('answerable'))} no-answer** "
        f"(total **{len(test_recs)}**).\n\n"
        "---\n"
    )

    for rec in test_recs:
        if rec.get("answerable"):
            targets = rec.get("expected_targets") or []
            if not targets:
                insufficient.append(rec["id"])
            md_sections.append(f"## {rec['id']} — ANSWERABLE\n")
            md_sections.append(f"**Query:** {rec['query']}\n\n")
            md_sections.append(
                f"| Field | Value |\n|---|---|\n"
                f"| expected_intent | `{rec.get('expected_intent')}` |\n"
                f"| router_prediction | `{rec.get('router_prediction')}` |\n"
                f"| task_type | `{rec.get('task_type')}` |\n"
                f"| difficulty | `{rec.get('difficulty')}` |\n"
                f"| legal_domain | `{rec.get('legal_domain')}` |\n"
                f"| group_id | `{rec.get('group_id')}` |\n\n"
            )
            for i, t in enumerate(targets, start=1):
                chunk = chunk_index.get(t.get("source_chunk_id") or "", {})
                title = (chunk.get("title") or "").strip()
                excerpt = make_excerpt(chunk.get("text") or "")
                if not excerpt:
                    insufficient.append(rec["id"])
                csv_rows.append(
                    {
                        "id": rec["id"],
                        "answerable": "true",
                        "query": rec["query"],
                        "expected_intent": rec.get("expected_intent", ""),
                        "router_prediction": rec.get("router_prediction", ""),
                        "task_type": rec.get("task_type", ""),
                        "difficulty": rec.get("difficulty", ""),
                        "legal_domain": rec.get("legal_domain", ""),
                        "group_id": rec.get("group_id", ""),
                        "n_targets": len(targets),
                        "target_index": i,
                        "expected_act": t.get("act", ""),
                        "expected_section": t.get("section", ""),
                        "source_document": t.get("source_document", ""),
                        "section_title": title,
                        "source_excerpt": excerpt,
                        "source_text_sha256": t.get("source_text_sha256", ""),
                        "source_chunk_id": t.get("source_chunk_id", ""),
                        "no_answer_reason": "",
                        "corpus_presence_evidence": "",
                        "review_decision": "",
                        "review_notes": "",
                        "reviewed_by": "",
                    }
                )
                md_sections.append(f"### Target {i}/{len(targets)}\n")
                md_sections.append(
                    f"- **Act:** `{t.get('act')}`  \n"
                    f"- **Section:** `{t.get('section')}`  \n"
                    f"- **Source document:** `{t.get('source_document')}`  \n"
                    f"- **Title:** {title or '_(none)_'}  \n"
                    f"- **source_text_sha256:** `{t.get('source_text_sha256')}`  \n"
                    f"- **source_chunk_id:** `{t.get('source_chunk_id')}`  \n\n"
                    f"**Source excerpt:**\n\n> {excerpt}\n\n"
                )
            md_sections.append(
                "**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` "
                "→ leave blank in CSV until review.\n\n---\n"
            )
        else:
            reason, evidence = no_answer_evidence(rec, manifest_docs)
            csv_rows.append(
                {
                    "id": rec["id"],
                    "answerable": "false",
                    "query": rec["query"],
                    "expected_intent": rec.get("expected_intent", ""),
                    "router_prediction": rec.get("router_prediction", ""),
                    "task_type": rec.get("task_type", ""),
                    "difficulty": rec.get("difficulty", ""),
                    "legal_domain": rec.get("legal_domain", ""),
                    "group_id": rec.get("group_id", ""),
                    "n_targets": 0,
                    "target_index": "",
                    "expected_act": "",
                    "expected_section": "",
                    "source_document": "",
                    "section_title": "",
                    "source_excerpt": "",
                    "source_text_sha256": "",
                    "source_chunk_id": "",
                    "no_answer_reason": reason,
                    "corpus_presence_evidence": evidence,
                    "review_decision": "",
                    "review_notes": "",
                    "reviewed_by": "",
                }
            )
            md_sections.append(f"## {rec['id']} — NO-ANSWER\n")
            md_sections.append(f"**Query:** {rec['query']}\n\n")
            md_sections.append(
                f"| Field | Value |\n|---|---|\n"
                f"| task_type | `{rec.get('task_type')}` |\n"
                f"| difficulty | `{rec.get('difficulty')}` |\n"
                f"| legal_domain | `{rec.get('legal_domain')}` |\n"
                f"| group_id | `{rec.get('group_id')}` |\n\n"
                f"**Reason believed unanswerable:** {reason}\n\n"
                f"**Corpus-presence evidence:** {evidence}\n\n"
                "**Reviewer fields:** leave blank in CSV until review.\n\n---\n"
            )

    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with OUT_CSV.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(csv_rows)

    OUT_MD.write_text("".join(md_sections), encoding="utf-8")

    print("Validating review pack…")
    errors = validate(test_recs, all_recs, chunk_index, insufficient)
    # Also validate CSV row identity coverage
    csv_ids = {row["id"] for row in csv_rows}
    test_ids = {r["id"] for r in test_recs}
    if csv_ids != test_ids:
        errors.append(f"CSV id set mismatch: missing={test_ids-csv_ids} extra={csv_ids-test_ids}")

    ans_csv = [r for r in csv_rows if r["answerable"] == "true"]
    noa_csv = [r for r in csv_rows if r["answerable"] == "false"]
    # answerable may expand to multiple rows; unique ids
    ans_ids = {r["id"] for r in ans_csv}
    noa_ids = {r["id"] for r in noa_csv}
    if len(ans_ids) != 60:
        errors.append(f"CSV answerable unique ids={len(ans_ids)}")
    if len(noa_ids) != 5:
        errors.append(f"CSV no-answer unique ids={len(noa_ids)}")

    empty_excerpt = [
        r["id"] for r in ans_csv if not (r.get("source_excerpt") or "").strip()
    ]
    if empty_excerpt:
        errors.append(f"Empty excerpts: {empty_excerpt}")
        insufficient.extend(empty_excerpt)

    print(f"Wrote {OUT_CSV}")
    print(f"Wrote {OUT_MD}")
    print(f"CSV rows (incl. multi-target expansion): {len(csv_rows)}")
    print(f"Unique test ids: {len(csv_ids)}")
    print(f"Answerable ids: {len(ans_ids)}  No-answer ids: {len(noa_ids)}")

    if errors:
        print("VALIDATION ERRORS:")
        for e in errors:
            print(" -", e)
        raise SystemExit(1)

    print("VALIDATION: PASS")
    if insufficient:
        print("Records flagged insufficient evidence:", sorted(set(insufficient)))
    else:
        print("Records without sufficient source evidence: none")


if __name__ == "__main__":
    main()
