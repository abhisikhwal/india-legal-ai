"""
Apply AI-assisted source-evidence review decisions from
benchmark/reviews/test_review_pack_reviewed.csv to the candidate pool.

Does NOT:
  - set human_verified
  - run retrieval against held-out test
  - refill / reshuffle the test set
"""
from __future__ import annotations

import csv
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from legal_ai.intents.classifier import parse_intent

REVIEWED_CSV = ROOT / "benchmark" / "reviews" / "test_review_pack_reviewed.csv"
CANDIDATES = ROOT / "benchmark" / "candidates.jsonl"
REVIEW_REQUIRED = ROOT / "benchmark" / "review_required.jsonl"
TEST_OUT = ROOT / "benchmark" / "test_v0.9.jsonl"
DEV_OUT = ROOT / "benchmark" / "dev_v0.9.jsonl"
META_OUT = ROOT / "benchmark" / "benchmark_metadata.json"
FINGERPRINT = ROOT / "data" / "corpus_fingerprint.json"
REJECTED_AUDIT = ROOT / "benchmark" / "rejected_from_test_review.jsonl"

BENCHMARK_VERSION = "v0.9-source-reviewed"
SCHEMA_VERSION = "3C+ai_review"
REVIEW_METHOD = "AI_ASSISTED_SOURCE_REVIEW"


# Exact edits from review_notes (conservative; no invented changes).
EDIT_SPECS: dict[str, dict] = {
    "c007": {
        "query": (
            "What offence covers a husband or his relative subjecting a woman "
            "to cruelty under IPC?"
        ),
        # Keep IPC §498A and offence_scope
    },
    "c008": {
        "query": (
            "What is the punishment for cruelty to a wife by her husband or "
            "his relatives?"
        ),
    },
    "c011": {
        # Make §405 the sole expected target
        "keep_sections": {"405"},
    },
    "c019": {
        "query": "What are the two kinds of kidnapping under IPC?",
    },
    "c045": {
        "query": "What is the minimum sentence for rape under IPC §376?",
        # Keep penalty_min
    },
    "c073": {
        "query": (
            "What is the punishment for consumption of a narcotic drug or "
            "psychotropic substance?"
        ),
    },
    "c091": {
        "query": (
            "Which constitutional provision addresses the right to education?"
        ),
        "expected_intent": "statute_text",
    },
    "c094": {
        "query": (
            "What remedy does Article 32 guarantee for enforcement of "
            "fundamental rights?"
        ),
    },
    "c110": {
        # Use §19 as the sole expected target
        "keep_sections": {"19"},
    },
    "c117": {
        # Make §65 the sole expected target
        "keep_sections": {"65"},
    },
    "c118": {
        # Make §55 the sole expected target
        "keep_sections": {"55"},
    },
    "c122": {
        "query": "Which provision governs specific performance of contracts?",
        "expected_intent": "statute_text",
    },
    "c124": {
        "query": (
            "When does an appeal lie from an original decree under the CPC?"
        ),
    },
    "c143": {
        "query": (
            "Which acts are not considered copyright infringement under "
            "Indian law?"
        ),
    },
    "c152": {
        "query": (
            "What procedure does the District Commission follow after admitting "
            "a complaint about defective goods?"
        ),
        "expected_intent": "procedure",
    },
    "c154": {
        # Keep §138 only
        "keep_sections": {"138"},
    },
    "c155": {
        "query": (
            "When does a bounced cheque amount to an offence under the "
            "Negotiable Instruments Act?"
        ),
        "expected_intent": "offence_scope",
    },
    "c163": {
        "query": (
            "Which provision addresses concealment of income under the "
            "Income Tax Act?"
        ),
        "expected_intent": "statute_text",
    },
    "c180": {
        "query": (
            "How long can someone be imprisoned for kidnapping or abducting "
            "a woman to compel her marriage?"
        ),
    },
    "c189": {
        "query": (
            "What rights are provided by the Transgender Persons "
            "(Protection of Rights) Act 2019?"
        ),
        "source_basis": (
            "Transgender Persons (Protection of Rights) Act 2019 not in "
            "indexed corpus"
        ),
        "notes_append": (
            "AI_ASSISTED_SOURCE_REVIEW EDIT: narrowed no-answer query to the "
            "specific Act named as absent from the corpus."
        ),
    },
}


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def write_jsonl(path: Path, records: list[dict]) -> None:
    with path.open("w", encoding="utf-8") as f:
        for rec in records:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def load_decisions() -> dict[str, tuple[str, str]]:
    """Return {id: (decision, notes)} at unique-record level."""
    rows = list(csv.DictReader(REVIEWED_CSV.open(encoding="utf-8-sig")))
    by_id: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        by_id[r["id"]].append(r)

    out: dict[str, tuple[str, str]] = {}
    for rid, rs in by_id.items():
        decisions = {(r.get("review_decision") or "").strip().upper() for r in rs}
        if len(decisions) != 1:
            raise SystemExit(f"Conflicting decisions for {rid}: {decisions}")
        decision = next(iter(decisions))
        notes = (rs[0].get("review_notes") or "").strip()
        out[rid] = (decision, notes)
    return out


def apply_edit(rec: dict, spec: dict, review_notes: str) -> dict:
    rec = dict(rec)
    if "query" in spec:
        rec["query"] = spec["query"]
    if "expected_intent" in spec:
        rec["expected_intent"] = spec["expected_intent"]
    if "keep_sections" in spec:
        keep = set(spec["keep_sections"])
        new_targets = [t for t in rec["expected_targets"] if t["section"] in keep]
        if not new_targets:
            raise SystemExit(f"{rec['id']}: keep_sections {keep} matched no targets")
        rec["expected_targets"] = new_targets
        # Refresh top-level provenance pointers to the sole / first retained target
        t0 = new_targets[0]
        rec["source_document"] = t0["source_document"]
        rec["source_section"] = t0["section"]
    if "source_basis" in spec:
        rec["source_basis"] = spec["source_basis"]

    # Regenerated diagnostic router prediction after query edits
    intent, _topic = parse_intent(rec["query"])
    rec["router_prediction"] = intent

    note = (
        f"AI_ASSISTED_SOURCE_REVIEW EDIT applied. Original review note: {review_notes}"
    )
    if spec.get("notes_append"):
        note = f"{note} | {spec['notes_append']}"
    existing = (rec.get("notes") or "").strip()
    rec["notes"] = f"{existing} | {note}".strip(" |") if existing else note

    rec["review_status"] = "ai_source_reviewed"
    rec["review_method"] = REVIEW_METHOD
    # Explicitly NOT human-verified
    rec["human_review_status"] = "unreviewed"
    if rec.get("verification_status") == "human_verified":
        raise SystemExit(f"{rec['id']}: refused to keep human_verified")
    if rec.get("verification_status") not in ("source_validated", "candidate"):
        rec["verification_status"] = "source_validated" if rec.get("answerable") else "candidate"
    return rec


def mark_approved(rec: dict, review_notes: str) -> dict:
    rec = dict(rec)
    rec["review_status"] = "ai_source_reviewed"
    rec["review_method"] = REVIEW_METHOD
    rec["human_review_status"] = "unreviewed"
    if rec.get("verification_status") == "human_verified":
        raise SystemExit(f"{rec['id']}: refused to keep human_verified")
    note = "AI_ASSISTED_SOURCE_REVIEW APPROVE — passed source-evidence review."
    if review_notes:
        note += f" Reviewer note: {review_notes}"
    existing = (rec.get("notes") or "").strip()
    rec["notes"] = f"{existing} | {note}".strip(" |") if existing else note
    return rec


def mark_uncertain(rec: dict, review_notes: str) -> dict:
    rec = dict(rec)
    rec["split"] = None  # not evaluable held-out
    rec["review_status"] = "review_required"
    rec["review_method"] = REVIEW_METHOD
    rec["human_review_status"] = "unreviewed"
    note = (
        "AI_ASSISTED_SOURCE_REVIEW UNCERTAIN — quarantined from evaluable "
        f"held-out test. Reviewer note: {review_notes}"
    )
    existing = (rec.get("notes") or "").strip()
    rec["notes"] = f"{existing} | {note}".strip(" |") if existing else note
    return rec


def main() -> None:
    decisions = load_decisions()
    counts = Counter(d for d, _ in decisions.values())
    print("Decision counts:", dict(counts))
    if counts.get("APPROVE") != 30 or counts.get("EDIT") != 20 \
            or counts.get("REJECT") != 13 or counts.get("UNCERTAIN") != 2:
        raise SystemExit(f"Unexpected decision counts: {dict(counts)}")

    all_recs = load_jsonl(CANDIDATES)
    by_id = {r["id"]: r for r in all_recs}

    # Sanity: every reviewed ID must exist and currently be in test
    for rid in decisions:
        if rid not in by_id:
            raise SystemExit(f"Reviewed id not in candidates: {rid}")
        if by_id[rid].get("split") != "test":
            raise SystemExit(f"Reviewed id {rid} is not split=test")

    retained: list[dict] = []
    quarantined: list[dict] = []
    rejected_audit: list[dict] = []
    removed_ids: list[str] = []

    for rec in all_recs:
        rid = rec["id"]
        if rid not in decisions:
            # Dev / unreviewed records — leave split/group intact
            out = dict(rec)
            out.setdefault("review_status", "unreviewed")
            out.setdefault("review_method", None)
            retained.append(out)
            continue

        decision, notes = decisions[rid]
        if decision == "APPROVE":
            retained.append(mark_approved(rec, notes))
        elif decision == "EDIT":
            if rid not in EDIT_SPECS:
                raise SystemExit(f"EDIT id {rid} missing EDIT_SPECS entry")
            retained.append(apply_edit(rec, EDIT_SPECS[rid], notes))
        elif decision == "REJECT":
            audit = dict(rec)
            audit["review_status"] = "rejected_ai_source_review"
            audit["review_method"] = REVIEW_METHOD
            audit["human_review_status"] = "unreviewed"
            audit["split"] = None
            audit["notes"] = (
                f"{(rec.get('notes') or '').strip()} | "
                f"AI_ASSISTED_SOURCE_REVIEW REJECT — removed from benchmark. "
                f"Reason: {notes}"
            ).strip(" |")
            rejected_audit.append(audit)
            removed_ids.append(rid)
        elif decision == "UNCERTAIN":
            quarantined.append(mark_uncertain(rec, notes))
        else:
            raise SystemExit(f"Unknown decision {decision} for {rid}")

    # Write primary candidate pool (retained only — rejects removed)
    write_jsonl(CANDIDATES, retained)
    write_jsonl(REVIEW_REQUIRED, quarantined)
    write_jsonl(REJECTED_AUDIT, rejected_audit)

    test_recs = [r for r in retained if r.get("split") == "test"]
    dev_recs = [r for r in retained if r.get("split") == "dev"]
    write_jsonl(TEST_OUT, test_recs)
    write_jsonl(DEV_OUT, dev_recs)

    # Leakage check
    test_groups = {r["group_id"] for r in test_recs}
    dev_groups = {r["group_id"] for r in dev_recs}
    overlap = test_groups & dev_groups
    if overlap:
        raise SystemExit(f"Dev/test group overlap: {sorted(overlap)}")

    # Fingerprint / metadata
    fp = {}
    if FINGERPRINT.exists():
        fp = json.loads(FINGERPRINT.read_text(encoding="utf-8"))

    ans_test = sum(1 for r in test_recs if r.get("answerable"))
    noa_test = sum(1 for r in test_recs if not r.get("answerable"))
    ans_all = sum(1 for r in retained if r.get("answerable"))
    noa_all = sum(1 for r in retained if not r.get("answerable"))

    meta = {
        "benchmark_version": BENCHMARK_VERSION,
        "schema_version": SCHEMA_VERSION,
        "review_method": REVIEW_METHOD,
        "review_status_wording": "ai_source_reviewed",
        "review_disclaimer": (
            "The held-out set underwent AI-assisted source-evidence review against "
            "the supplied statutory excerpts. It has not been independently "
            "validated by a legal expert."
        ),
        "candidate_generator_method": "scripts/build_candidates.py (Phase 3C) + AI_ASSISTED_SOURCE_REVIEW",
        "candidate_generator_date": datetime.now(timezone.utc).isoformat(),
        "corpus_manifest_sha256": fp.get(
            "manifest_sha256",
            "3694c10402d212442f7ec4ab1f247cf5d6c920735d2faffdf77ff057a580e667",
        ),
        "corpus_content_sha256": fp.get(
            "corpus_content_sha256",
            "8c2e18c9c9848271f952a55e891157013aef3f1481a8410e860b6a17ce88c590",
        ),
        "candidate_count": len(retained),
        "answerable_count": ans_all,
        "no_answer_count": noa_all,
        "dev_count": len(dev_recs),
        "test_count": len(test_recs),
        "test_answerable_count": ans_test,
        "test_no_answer_count": noa_test,
        "test_group_count": len(test_groups),
        "dev_group_count": len(dev_groups),
        "review_decision_counts": {
            "APPROVE": 30,
            "EDIT": 20,
            "REJECT": 13,
            "UNCERTAIN": 2,
        },
        "rejected_ids_removed": removed_ids,
        "uncertain_ids_quarantined": [r["id"] for r in quarantined],
        "frozen_artifacts": {
            "test": "benchmark/test_v0.9.jsonl",
            "dev": "benchmark/dev_v0.9.jsonl",
            "review_required": "benchmark/review_required.jsonl",
            "rejected_audit": "benchmark/rejected_from_test_review.jsonl",
        },
        "notes": (
            "verification_status never set to human_verified by this review. "
            "review_status='ai_source_reviewed' means AI-assisted source-evidence "
            "review only. Quality preferred over maintaining n=65 held-out size."
        ),
    }
    META_OUT.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")

    print("\n=== APPLY SUMMARY ===")
    print(f"Retained candidates: {len(retained)}")
    print(f"Dev: {len(dev_recs)}  Test (evaluable): {len(test_recs)}")
    print(f"Test answerable: {ans_test}  no-answer: {noa_test}")
    print(f"Test groups: {len(test_groups)}")
    print(f"Rejected removed: {len(removed_ids)} -> {removed_ids}")
    print(f"Uncertain quarantined: {[r['id'] for r in quarantined]}")
    print(f"Group overlap: {len(overlap)}")
    print(f"Wrote {CANDIDATES}")
    print(f"Wrote {TEST_OUT}")
    print(f"Wrote {DEV_OUT}")
    print(f"Wrote {REVIEW_REQUIRED}")
    print(f"Wrote {REJECTED_AUDIT}")
    print(f"Wrote {META_OUT}")


if __name__ == "__main__":
    main()
