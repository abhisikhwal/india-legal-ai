"""
Lightweight benchmark review workflow (Phase 3B).

Supports:
  - CSV export for spreadsheet review
  - CSV import (applying APPROVE/EDIT/REJECT decisions back to JSONL)
  - Interactive CLI review of individual records

Rules:
  - human_verified is NEVER set automatically.
  - A record's verification_status becomes 'human_verified' only when
    an explicit human reviewer marks APPROVE in the CSV (and
    import_csv is run with --mark-verified).

Usage:
  # Export CSV for review
  python -m legal_ai.evaluation.review export

  # Run interactive CLI
  python -m legal_ai.evaluation.review interactive

  # Import reviewed CSV back
  python -m legal_ai.evaluation.review import reviewed.csv
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]

CANDIDATES_PATH = ROOT / "benchmark" / "candidates.jsonl"
REVIEW_CSV_PATH = ROOT / "benchmark" / "review_queue.csv"

CSV_FIELDS = [
    "id", "split", "query", "legal_domain", "task_type", "difficulty",
    "answerable", "expected_intent", "router_prediction",  # Phase 3C: both fields
    "query_type", "expected_acts", "expected_sections",
    "source_document", "source_section", "source_basis",
    "group_id", "provenance_status", "semantic_status",    # Phase 3C: status dims
    "human_review_status", "verification_status", "notes",
    # Review decision columns
    "APPROVE", "EDIT", "REJECT", "reviewer_notes",
]


# ─── I/O helpers ─────────────────────────────────────────────────────────────

def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.read_text("utf-8").splitlines() if l.strip()]


def save_jsonl(records: list[dict], path: Path) -> None:
    path.write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in records) + "\n",
        encoding="utf-8",
    )


def _targets_to_acts(targets: list[dict]) -> str:
    return "; ".join(str(t.get("act") or "") for t in targets)


def _targets_to_sections(targets: list[dict]) -> str:
    return "; ".join(str(t.get("section") or "") for t in targets)


# ─── CSV export ──────────────────────────────────────────────────────────────

def export_csv(
    records: list[dict],
    path: Path,
    *,
    priority_order: bool = True,
) -> None:
    """
    Export records to a reviewable CSV.

    Prioritises: test → no-answer → hard → ambiguous/cross_reference → others.
    """

    def _pri(rec: dict) -> int:
        split = rec.get("split")
        task  = rec.get("task_type")
        diff  = rec.get("difficulty")
        ans   = rec.get("answerable")
        if split == "test":           return 1
        if not ans:                   return 2
        if diff == "hard":            return 3
        if task in ("ambiguous", "cross_reference"): return 4
        return 5

    if priority_order:
        records = sorted(records, key=lambda r: (_pri(r), r.get("id", "")))

    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=CSV_FIELDS, extrasaction="ignore")
        writer.writeheader()
        for rec in records:
            targets = rec.get("expected_targets", [])
            row = {
                **{f: rec.get(f, "") for f in CSV_FIELDS},
                "expected_acts":      _targets_to_acts(targets),
                "expected_sections":  _targets_to_sections(targets),
                "source_basis":       (rec.get("source_basis") or "")[:250],
                "router_prediction":  rec.get("router_prediction", ""),
                "provenance_status":  rec.get("provenance_status", ""),
                "semantic_status":    rec.get("semantic_status", ""),
                "human_review_status": rec.get("human_review_status", "unreviewed"),
                "APPROVE": "",
                "EDIT":    "",
                "REJECT":  "",
                "reviewer_notes": "",
            }
            writer.writerow(row)

    print(f"[OK] Exported {len(records)} records → {path}")


# ─── CSV import ──────────────────────────────────────────────────────────────

def import_csv(
    csv_path: Path,
    records: list[dict],
    *,
    mark_human_verified: bool = False,
) -> tuple[list[dict], dict]:
    """
    Apply APPROVE/EDIT/REJECT decisions from a reviewed CSV back to records.

    IMPORTANT: mark_human_verified must only be True after genuine human review.
    This function does NOT set human_verified unless mark_human_verified=True AND
    the record has APPROVE='yes'.

    Returns (updated_records, stats).
    """
    # Build lookup by id
    by_id = {r["id"]: r for r in records}

    stats = {"approved": 0, "rejected": 0, "edited": 0, "skipped": 0, "not_found": 0}

    with csv_path.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            rid = row.get("id", "").strip()
            if rid not in by_id:
                stats["not_found"] += 1
                continue

            rec    = by_id[rid]
            approve = (row.get("APPROVE") or "").strip().lower()
            reject  = (row.get("REJECT")  or "").strip().lower()
            edit    = (row.get("EDIT")    or "").strip().lower()
            notes   = (row.get("reviewer_notes") or "").strip()

            if notes:
                rec["notes"] = notes

            if reject in ("yes", "1", "true", "x"):
                rec["verification_status"] = "rejected"
                stats["rejected"] += 1
            elif approve in ("yes", "1", "true", "x"):
                if mark_human_verified:
                    rec["verification_status"] = "human_verified"
                stats["approved"] += 1
            elif edit in ("yes", "1", "true", "x"):
                stats["edited"] += 1
            else:
                stats["skipped"] += 1

    return records, stats


# ─── Interactive review ───────────────────────────────────────────────────────

def interactive_review(
    records: list[dict],
    *,
    filter_split: str | None = None,
    filter_status: str = "candidate",
    max_records: int = 20,
) -> list[dict]:
    """
    Interactive CLI review.  Reviewer sets APPROVE / EDIT / REJECT.
    Does NOT set human_verified.

    Returns the updated records list.
    """
    to_review = [
        r for r in records
        if r.get("verification_status") == filter_status
        and (filter_split is None or r.get("split") == filter_split)
    ][:max_records]

    if not to_review:
        print(f"No records with status='{filter_status}' to review.")
        return records

    by_id = {r["id"]: r for r in records}

    for i, rec in enumerate(to_review, 1):
        print(f"\n{'─'*60}")
        print(f"[{i}/{len(to_review)}] id={rec['id']}  split={rec.get('split')}  "
              f"difficulty={rec.get('difficulty')}  task={rec.get('task_type')}")
        print(f"Domain: {rec.get('legal_domain')} | Intent: {rec.get('expected_intent')}")
        print(f"Query:  {rec['query']}")
        targets = rec.get("expected_targets", [])
        for t in targets:
            print(f"  Target: {t.get('act')} §{t.get('section')} "
                  f"(doc: {t.get('source_document')})")
        print(f"Source basis: {(rec.get('source_basis') or '')[:150]}")
        print(f"Notes: {rec.get('notes','')}")

        while True:
            choice = input("Decision [a=approve / r=reject / s=skip / q=quit]: ").strip().lower()
            if choice in ("a", "r", "s", "q"):
                break
            print("  Enter a, r, s, or q.")

        if choice == "q":
            print("Quitting early.")
            break
        elif choice == "r":
            note = input("Rejection reason: ").strip()
            by_id[rec["id"]]["verification_status"] = "rejected"
            if note:
                by_id[rec["id"]]["notes"] = note
        elif choice == "a":
            # INTENTIONALLY do not set human_verified here —
            # only import_csv with --mark-verified should do that
            print("  Marked for approval (human_verified must be set via import_csv --mark-verified).")
        # 's' → skip, no change

    return list(by_id.values())


# ─── CLI entry point ──────────────────────────────────────────────────────────

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Benchmark review workflow"
    )
    sub = parser.add_subparsers(dest="command")

    # export
    exp = sub.add_parser("export", help="Export candidates to review CSV")
    exp.add_argument("--out", type=Path, default=REVIEW_CSV_PATH)

    # import
    imp = sub.add_parser("import", help="Import reviewed CSV decisions")
    imp.add_argument("csv_path", type=Path)
    imp.add_argument("--mark-verified", action="store_true",
                     help="Set human_verified for APPROVE rows (use with caution)")

    # interactive
    it = sub.add_parser("interactive", help="Interactive CLI review")
    it.add_argument("--split", choices=["dev", "test"], default=None)
    it.add_argument("--max",  type=int, default=10)

    args = parser.parse_args(argv)

    if args.command == "export":
        records = load_jsonl(CANDIDATES_PATH)
        export_csv(records, args.out)

    elif args.command == "import":
        records = load_jsonl(CANDIDATES_PATH)
        updated, stats = import_csv(
            args.csv_path,
            records,
            mark_human_verified=args.mark_verified,
        )
        save_jsonl(updated, CANDIDATES_PATH)
        print(f"[OK] Import complete: {stats}")

    elif args.command == "interactive":
        records = load_jsonl(CANDIDATES_PATH)
        updated = interactive_review(records, filter_split=args.split, max_records=args.max)
        save_jsonl(updated, CANDIDATES_PATH)
        print("[OK] Records saved.")

    else:
        parser.print_help()

    return 0


if __name__ == "__main__":
    sys.exit(main())
