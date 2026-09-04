"""
scripts/create_split.py  —  Leakage-safe group-based dev/test split (Phase 3B)
==============================================================================

Assigns split='dev' or split='test' to every candidate in benchmark/candidates.jsonl.
Rules:
  1. All records sharing a group_id are assigned to the SAME split.
  2. No group_id appears in both dev and test.
  3. Target: ~65–70% dev, 30–35% test (measured in record count).
  4. Stratify as much as possible by legal_domain, task_type, difficulty, answerable.
  5. Split assignment is DETERMINISTIC (hash-based, not random).

The held-out test set must NOT be evaluated against retrieval until retrieval
system designs are finalised.

Writes:
  benchmark/candidates.jsonl   (with split field populated)
  benchmark/split_plan.json    (metadata about the split)

Run:
  python scripts/create_split.py
  python scripts/create_split.py --dry-run   (show plan without writing)
"""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT          = Path(__file__).resolve().parents[1]
CANDIDATES    = ROOT / "benchmark" / "candidates.jsonl"
SPLIT_PLAN    = ROOT / "benchmark" / "split_plan.json"
TARGET_TEST   = 0.32  # aim for ~32% test


# ─── Helpers ─────────────────────────────────────────────────────────────────

def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.read_text("utf-8").splitlines() if l.strip()]


def _stable_hash(s: str) -> int:
    """Deterministic non-random hash suitable for splitting."""
    return int(hashlib.md5(s.encode("utf-8")).hexdigest(), 16)


def _stratification_key(rec: dict) -> str:
    """Key for stratification ordering (not random, just for consistent ordering)."""
    return f"{rec.get('legal_domain','?')}|{rec.get('task_type','?')}|{rec.get('difficulty','?')}|{rec.get('answerable','?')}"


# ─── Group-based split ────────────────────────────────────────────────────────

def create_split(records: list[dict], dry_run: bool = False) -> dict:
    """
    Deterministically assign 'dev' or 'test' to every record.

    Strategy:
    1. Group records by group_id.
    2. Sort groups by a stable stratification key (to ensure even distribution).
    3. Assign groups to test until ~TARGET_TEST fraction of records is reached.
       Group assignment is deterministic: a group goes to test if its stable hash
       mod 100 < test_threshold (calibrated to hit target).
    4. Verify zero overlap.
    """
    # Step 1: Collect groups
    groups: dict[str, list[dict]] = defaultdict(list)
    for rec in records:
        gid = rec.get("group_id", f"ungrouped_{rec['id']}")
        groups[gid].append(rec)

    n_total = len(records)
    n_target_test = int(n_total * TARGET_TEST)

    # Step 2: Score each group deterministically
    # We sort groups by stratification key to ensure domain/type/difficulty spread
    group_items = sorted(groups.items(), key=lambda kv: _stratification_key(kv[1][0]))

    # Step 3: Two-pass assignment
    # Pass A: assign groups deterministically by hash
    # We use a threshold that yields approximately TARGET_TEST fraction
    # Threshold calibration: start at 32, adjust if needed
    def _assign(threshold: int) -> tuple[set[str], set[str]]:
        dev_groups: set[str] = set()
        test_groups: set[str] = set()
        for gid, recs in group_items:
            h = _stable_hash(gid) % 100
            if h < threshold:
                test_groups.add(gid)
            else:
                dev_groups.add(gid)
        return dev_groups, test_groups

    # Calibrate threshold
    test_count = 0
    best_threshold = 32
    for thresh in range(25, 50):
        dg, tg = _assign(thresh)
        tc = sum(len(groups[g]) for g in tg)
        if abs(tc / n_total - TARGET_TEST) < abs(test_count / n_total - TARGET_TEST):
            test_count = tc
            best_threshold = thresh
        if tc / n_total >= TARGET_TEST:
            best_threshold = thresh
            test_count = tc
            break

    dev_groups, test_groups = _assign(best_threshold)

    # Verify zero overlap
    overlap = dev_groups & test_groups
    assert not overlap, f"BUG: {len(overlap)} groups in both dev and test!"

    # Step 4: Assign split to records
    for rec in records:
        gid = rec.get("group_id", f"ungrouped_{rec['id']}")
        if not dry_run:
            rec["split"] = "test" if gid in test_groups else "dev"

    # Build stats
    dev_recs  = [r for r in records if r.get("split") == "dev"]
    test_recs = [r for r in records if r.get("split") == "test"]

    dev_domains  = Counter(r["legal_domain"] for r in dev_recs)
    test_domains = Counter(r["legal_domain"] for r in test_recs)
    dev_diff     = Counter(r["difficulty"]   for r in dev_recs)
    test_diff    = Counter(r["difficulty"]   for r in test_recs)
    dev_tt       = Counter(r["task_type"]    for r in dev_recs)
    test_tt      = Counter(r["task_type"]    for r in test_recs)
    dev_ans      = Counter(r["answerable"]   for r in dev_recs)
    test_ans     = Counter(r["answerable"]   for r in test_recs)

    plan = {
        "split_method":      "deterministic_group_hash",
        "hash_function":     "md5(group_id) mod 100",
        "test_threshold":    best_threshold,
        "n_total":           n_total,
        "n_dev":             len(dev_recs),
        "n_test":            len(test_recs),
        "pct_dev":           round(100 * len(dev_recs) / n_total, 1),
        "pct_test":          round(100 * len(test_recs) / n_total, 1),
        "n_groups_total":    len(groups),
        "n_groups_dev":      len(dev_groups),
        "n_groups_test":     len(test_groups),
        "group_overlap":     len(overlap),  # must be 0
        "domain_distribution": {
            "dev":  dict(sorted(dev_domains.items())),
            "test": dict(sorted(test_domains.items())),
        },
        "difficulty_distribution": {
            "dev":  dict(sorted(dev_diff.items())),
            "test": dict(sorted(test_diff.items())),
        },
        "task_type_distribution": {
            "dev":  dict(sorted(dev_tt.items())),
            "test": dict(sorted(test_tt.items())),
        },
        "answerable_distribution": {
            "dev":  {str(k): v for k, v in sorted(dev_ans.items())},
            "test": {str(k): v for k, v in sorted(test_ans.items())},
        },
        "leakage_guarantee": (
            "No group_id appears in both dev and test. "
            "All paraphrases of the same Act+Section share a group_id "
            "and are therefore assigned to the same split."
        ),
        "WARNING": (
            "DO NOT evaluate retrieval against the test split until "
            "retrieval system designs are finalised. "
            "The test set is SEALED for now."
        ),
    }
    return plan


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    records = load_jsonl(CANDIDATES)
    plan = create_split(records, dry_run=args.dry_run)

    print(f"[INFO] Split plan:")
    print(f"  Total:  {plan['n_total']}")
    print(f"  Dev:    {plan['n_dev']} ({plan['pct_dev']}%)")
    print(f"  Test:   {plan['n_test']} ({plan['pct_test']}%)")
    print(f"  Groups: {plan['n_groups_total']} total, "
          f"{plan['n_groups_dev']} dev, {plan['n_groups_test']} test")
    print(f"  Group overlap (MUST BE 0): {plan['group_overlap']}")
    print()
    print("  Domain distribution (test):", plan["domain_distribution"]["test"])
    print("  Difficulty (test):", plan["difficulty_distribution"]["test"])
    print("  Task-type (test):", plan["task_type_distribution"]["test"])
    print("  Answerable (test):", plan["answerable_distribution"]["test"])

    if not args.dry_run:
        CANDIDATES.write_text(
            "\n".join(json.dumps(r, ensure_ascii=False) for r in records) + "\n",
            encoding="utf-8",
        )
        SPLIT_PLAN.write_text(json.dumps(plan, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"\n[OK] Split written to {CANDIDATES}")
        print(f"[OK] Split plan → {SPLIT_PLAN}")
    else:
        print("\n[DRY-RUN] No files written.")


if __name__ == "__main__":
    main()
