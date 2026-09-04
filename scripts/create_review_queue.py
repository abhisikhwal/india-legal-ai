"""
scripts/create_review_queue.py  —  Generate benchmark/review_queue.csv (Phase 3C)
==================================================================================

Prioritises records for human review:
  Priority 1 — proposed test-set records
  Priority 2 — all no-answer records
  Priority 3 — hard records
  Priority 4 — ambiguous / cross_reference task_type
  Priority 5 — provenance incomplete or invalid (empty-text chunks)
  Priority 6 — multi-target records
  Priority 7 — remaining dev records

Includes source evidence for valid records so reviewers can inspect:
  source document, Act, section, provenance_status, semantic_status,
  router_prediction vs expected_intent, and short source_basis excerpt.

Reviewers use columns: APPROVE, EDIT, REJECT, reviewer_notes.
human_review_status must be updated manually after review — it is
never set automatically by this script.

Run:
  python scripts/create_review_queue.py
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT        = Path(__file__).resolve().parents[1]
CANDIDATES  = ROOT / "benchmark" / "candidates.jsonl"
REVIEW_CSV  = ROOT / "benchmark" / "review_queue.csv"

COLUMNS = [
    "priority",
    "id",
    "split",
    "legal_domain",
    "task_type",
    "difficulty",
    "answerable",
    "expected_intent",        # semantic gold label (NOT from router)
    "router_prediction",      # diagnostic: what the current router predicts
    "intent_agreement",       # AGREE / DISAGREE for quick review filter
    "query_type",
    "group_id",
    "query",
    "expected_acts",          # derived from expected_targets for readability
    "expected_sections",      # derived from expected_targets for readability
    "n_targets",
    "source_document",
    "source_section",
    "source_basis",           # first 200 chars
    "provenance_status",      # Phase 3C
    "semantic_status",        # Phase 3C
    "human_review_status",    # Phase 3C
    "verification_status",
    "notes",
    # Review columns (blank for reviewer to fill in)
    "APPROVE",
    "EDIT",
    "REJECT",
    "reviewer_notes",
]


def _priority(rec: dict) -> int:
    """Lower number = higher priority for review."""
    split     = rec.get("split")
    task      = rec.get("task_type")
    diff      = rec.get("difficulty")
    ans       = rec.get("answerable")
    pstatus   = rec.get("provenance_status", "valid")
    n_tgts    = len(rec.get("expected_targets", []))

    if split == "test":
        return 1
    if not ans:                                          # no-answer
        return 2
    if diff == "hard":
        return 3
    if task in ("ambiguous", "cross_reference"):
        return 4
    if pstatus in ("incomplete", "invalid"):             # Phase 3C: empty-text chunks
        return 5
    if n_tgts > 1:
        return 6
    return 7


def main() -> None:
    records = [json.loads(l) for l in CANDIDATES.read_text("utf-8").splitlines() if l.strip()]

    # Sort by priority, then by id
    records_sorted = sorted(records, key=lambda r: (_priority(r), r["id"]))

    rows = []
    for rec in records_sorted:
        targets  = rec.get("expected_targets", [])
        acts     = "; ".join(str(t.get("act") or "")     for t in targets)
        secs     = "; ".join(str(t.get("section") or "") for t in targets)
        exp_int  = rec.get("expected_intent", "")
        rtr_pred = rec.get("router_prediction", "")
        agreement = "AGREE" if exp_int == rtr_pred else "DISAGREE"

        rows.append({
            "priority":           _priority(rec),
            "id":                 rec["id"],
            "split":              rec.get("split", ""),
            "legal_domain":       rec.get("legal_domain", ""),
            "task_type":          rec.get("task_type", ""),
            "difficulty":         rec.get("difficulty", ""),
            "answerable":         rec.get("answerable", ""),
            "expected_intent":    exp_int,
            "router_prediction":  rtr_pred,
            "intent_agreement":   agreement,
            "query_type":         rec.get("query_type", ""),
            "group_id":           rec.get("group_id", ""),
            "query":              rec["query"],
            "expected_acts":      acts,
            "expected_sections":  secs,
            "n_targets":          len(targets),
            "source_document":    rec.get("source_document", ""),
            "source_section":     rec.get("source_section", ""),
            "source_basis":       (rec.get("source_basis", "") or "")[:200],
            "provenance_status":  rec.get("provenance_status", ""),
            "semantic_status":    rec.get("semantic_status", ""),
            "human_review_status": rec.get("human_review_status", "unreviewed"),
            "verification_status": rec.get("verification_status", ""),
            "notes":              rec.get("notes", ""),
            "APPROVE":            "",
            "EDIT":               "",
            "REJECT":             "",
            "reviewer_notes":     "",
        })

    with REVIEW_CSV.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)

    n_test      = sum(1 for r in records if r.get("split") == "test")
    n_hard      = sum(1 for r in records if r.get("difficulty") == "hard")
    n_noanswer  = sum(1 for r in records if not r.get("answerable"))
    n_ambig     = sum(1 for r in records if r.get("task_type") in ("ambiguous", "cross_reference"))
    n_incomplete = sum(1 for r in records if r.get("provenance_status") in ("incomplete", "invalid"))
    n_disagree  = sum(1 for r in records if r.get("expected_intent") != r.get("router_prediction"))
    print(f"[OK] Review queue written → {REVIEW_CSV}")
    print(f"     Total rows:               {len(rows)}")
    print(f"     Priority 1 (test):        {n_test}")
    print(f"     Priority 2 (no-answer):   {n_noanswer}")
    print(f"     Priority 3 (hard):        {n_hard}")
    print(f"     Priority 4 (ambig/xref):  {n_ambig}")
    print(f"     Priority 5 (prov. issue): {n_incomplete}")
    print(f"     Intent DISAGREE rows:     {n_disagree} (review for expected_intent accuracy)")


if __name__ == "__main__":
    main()
