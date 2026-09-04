"""
Programmatic benchmark validator (Phase 3C).

Checks:
  - Schema adherence (via schema.py)
  - Duplicate IDs and queries
  - Source document presence in corpus_manifest.csv
  - group_id: no overlap between dev and test splits
  - expected_targets: act and section fields populated for answerable records
  - verification_status: no record is auto-marked human_verified

Does NOT check vectorstore chunk existence or hash matching here;
that is validate_sources.py's job (requires vectorstore access).

Usage:
  python -m legal_ai.evaluation.validator
  python -m legal_ai.evaluation.validator --candidates path/to/candidates.jsonl
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]

DEFAULT_CANDIDATES = ROOT / "benchmark" / "candidates.jsonl"
DEFAULT_LEGACY     = ROOT / "benchmark" / "legacy_21.jsonl"
DEFAULT_MANIFEST   = ROOT / "data" / "corpus_manifest.csv"

from legal_ai.evaluation.schema import (
    LEGAL_DOMAINS,
    QUERY_TYPES,
    DIFFICULTY_LEVELS,
    VERIFICATION_STATUSES,
    SPLITS,
    TASK_TYPES,
    EXPECTED_INTENTS,
    PROVENANCE_STATUSES,
    SEMANTIC_STATUSES,
    HUMAN_REVIEW_STATUSES,
    SHA256_EMPTY_STRING,
    validate_records,
)


# ─── Loaders ─────────────────────────────────────────────────────────────────

def load_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        raise FileNotFoundError(f"Not found: {path}")
    return [json.loads(l) for l in path.read_text("utf-8").splitlines() if l.strip()]


def load_manifest_filenames(path: Path) -> set[str]:
    """Return set of filenames from corpus_manifest.csv."""
    if not path.exists():
        return set()
    filenames: set[str] = set()
    with path.open(encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            fn = (row.get("filename") or "").strip()
            if fn:
                filenames.add(fn)
    return filenames


# ─── Audit ───────────────────────────────────────────────────────────────────

def audit(
    candidates_path: Path = DEFAULT_CANDIDATES,
    manifest_path:   Path = DEFAULT_MANIFEST,
    *,
    verbose: bool = True,
) -> dict:
    """
    Run full schema + provenance audit on candidates.jsonl.

    Returns a dict with audit results.
    """
    records = load_jsonl(candidates_path)
    manifest_files = load_manifest_filenames(manifest_path)

    errors:   list[str] = []
    warnings: list[str] = []

    # ── 1. Schema validation ─────────────────────────────────────────────────
    schema_errors = validate_records(records)
    errors.extend(schema_errors)

    # ── 2. Duplicate IDs ─────────────────────────────────────────────────────
    id_counts = Counter(r.get("id", "") for r in records)
    for rid, cnt in id_counts.items():
        if cnt > 1:
            errors.append(f"Duplicate id: '{rid}' appears {cnt} times")

    # ── 3. Duplicate queries ──────────────────────────────────────────────────
    query_counts: dict[str, list[str]] = defaultdict(list)
    for r in records:
        query_counts[r.get("query", "").strip().lower()].append(r.get("id", "?"))
    for q, ids in query_counts.items():
        if len(ids) > 1:
            warnings.append(f"Near-duplicate query shared by {ids}: '{q[:80]}'")

    # ── 4. No auto-human_verified / all start unreviewed ─────────────────────
    for r in records:
        if r.get("verification_status") == "human_verified":
            errors.append(
                f"Record {r.get('id')}: verification_status='human_verified' "
                f"set programmatically — this must only be set by a human reviewer."
            )
        hrs = r.get("human_review_status")
        if hrs not in HUMAN_REVIEW_STATUSES:
            errors.append(
                f"Record {r.get('id')}: invalid human_review_status='{hrs}'"
            )
        # Builder must never auto-approve
        if hrs == "approved" and r.get("verification_status") != "human_verified":
            errors.append(
                f"Record {r.get('id')}: human_review_status='approved' but "
                f"verification_status != 'human_verified' — inconsistent states."
            )

    # ── 5. Source document in manifest ────────────────────────────────────────
    missing_docs: list[str] = []
    for r in records:
        if not r.get("answerable"):
            continue
        for t in r.get("expected_targets", []):
            doc = t.get("source_document")
            if doc and doc not in manifest_files:
                missing_docs.append(f"Record {r.get('id')}: '{doc}' not in manifest")
    errors.extend(missing_docs)

    # ── 6. Answerable=true must have expected_targets ─────────────────────────
    for r in records:
        if r.get("answerable") is True and not r.get("expected_targets"):
            errors.append(f"Record {r.get('id')}: answerable=true but expected_targets is empty")

    # ── 7. group_id coverage and leakage check ────────────────────────────────
    dev_groups:  set[str] = set()
    test_groups: set[str] = set()
    null_split_count = 0
    for r in records:
        gid   = r.get("group_id", "")
        split = r.get("split")
        if split == "dev":
            dev_groups.add(gid)
        elif split == "test":
            test_groups.add(gid)
        elif split is None:
            null_split_count += 1

    group_overlap = dev_groups & test_groups
    for gid in sorted(group_overlap):
        errors.append(f"LEAKAGE: group_id '{gid}' appears in both dev and test splits!")

    # ── 7b. Phase 3C: source_text_sha256 must not be SHA256(empty) ───────────
    empty_sha_records: list[str] = []
    for r in records:
        for t in r.get("expected_targets", []):
            sha = t.get("source_text_sha256")
            if sha == SHA256_EMPTY_STRING:
                empty_sha_records.append(
                    f"Record {r.get('id')}: {t.get('act')} §{t.get('section')} "
                    f"has SHA256 of empty string — must be null"
                )
    errors.extend(empty_sha_records)

    # ── 7c. Phase 3C: split count invariants ─────────────────────────────────
    dev_recs  = [r for r in records if r.get("split") == "dev"]
    test_recs = [r for r in records if r.get("split") == "test"]
    dev_ans   = sum(1 for r in dev_recs  if r.get("answerable"))
    dev_no    = sum(1 for r in dev_recs  if not r.get("answerable"))
    test_ans  = sum(1 for r in test_recs if r.get("answerable"))
    test_no   = sum(1 for r in test_recs if not r.get("answerable"))
    if dev_ans + dev_no != len(dev_recs):
        errors.append(
            f"Split invariant violated: dev_ans({dev_ans}) + dev_no({dev_no}) "
            f"!= dev_total({len(dev_recs)})"
        )
    if test_ans + test_no != len(test_recs):
        errors.append(
            f"Split invariant violated: test_ans({test_ans}) + test_no({test_no}) "
            f"!= test_total({len(test_recs)})"
        )

    # ── 7d. Phase 3C: router_prediction vs expected_intent diagnostic ─────────
    disagree = [r for r in records
                if r.get("expected_intent") != r.get("router_prediction")]
    disagree_pct = 100 * len(disagree) / max(len(records), 1)

    # ── 8. Distribution analysis ──────────────────────────────────────────────
    domains   = Counter(r.get("legal_domain",  "?") for r in records)
    task_types = Counter(r.get("task_type",     "?") for r in records)
    intents   = Counter(r.get("expected_intent","?") for r in records)
    routers   = Counter(r.get("router_prediction","?") for r in records)
    pstatuses = Counter(r.get("provenance_status","?") for r in records)
    diffs     = Counter(r.get("difficulty",     "?") for r in records)
    vstatus   = Counter(r.get("verification_status","?") for r in records)
    splits    = Counter(r.get("split") for r in records)
    answerable = Counter(r.get("answerable") for r in records)

    # ── 9. Flag very small subgroups ─────────────────────────────────────────
    for dom, cnt in domains.items():
        if cnt < 3:
            warnings.append(f"Domain '{dom}' has only {cnt} records — too small for reported metrics")

    # Build result
    result = {
        "n_total":              len(records),
        "n_errors":             len(errors),
        "n_warnings":           len(warnings),
        "errors":               errors,
        "warnings":             warnings[:50],  # cap for display
        "duplicate_ids":        [r for r, c in id_counts.items() if c > 1],
        "group_overlap":        sorted(group_overlap),
        "null_split_count":     null_split_count,
        "missing_docs":         missing_docs,
        # Phase 3C
        "intent_disagree_count":  len(disagree),
        "intent_disagree_pct":    round(disagree_pct, 1),
        "split_invariants": {
            "dev_total":  len(dev_recs),
            "dev_ans":    dev_ans,
            "dev_no":     dev_no,
            "test_total": len(test_recs),
            "test_ans":   test_ans,
            "test_no":    test_no,
        },
        # Distributions
        "domains":              dict(sorted(domains.items(), key=lambda x: -x[1])),
        "task_types":           dict(sorted(task_types.items(), key=lambda x: -x[1])),
        "expected_intents":     dict(sorted(intents.items(), key=lambda x: -x[1])),
        "router_predictions":   dict(sorted(routers.items(), key=lambda x: -x[1])),
        "provenance_statuses":  dict(pstatuses),
        "difficulties":         dict(sorted(diffs.items(), key=lambda x: -x[1])),
        "verification_statuses": dict(vstatus),
        "splits":               {str(k): v for k, v in splits.items()},
        "answerable":           {str(k): v for k, v in answerable.items()},
    }

    if verbose:
        _print_report(result)

    return result


def _print_report(r: dict) -> None:
    status = "PASS" if r["n_errors"] == 0 else "FAIL"
    print(f"\n{'='*60}")
    print(f"BENCHMARK VALIDATOR — {status}")
    print(f"{'='*60}")
    print(f"  Total records:        {r['n_total']}")
    print(f"  Schema errors:        {r['n_errors']}")
    print(f"  Warnings:             {r['n_warnings']}")
    print(f"  Group leakage:        {len(r['group_overlap'])}")
    print(f"  Missing source docs:  {len(r['missing_docs'])}")
    print(f"  Null splits:          {r['null_split_count']}")
    print()
    if r["errors"]:
        print("  ERRORS:")
        for e in r["errors"][:20]:
            print(f"    {e}")
        if len(r["errors"]) > 20:
            print(f"    … and {len(r['errors'])-20} more")
    if r["warnings"]:
        print("  WARNINGS:")
        for w in r["warnings"][:10]:
            print(f"    {w}")
    print()
    print("  Domain distribution:")
    for k, v in r["domains"].items():
        pct = 100 * v / r["n_total"]
        print(f"    {k:<30} {v:>3} ({pct:.0f}%)")
    print()
    print("  Task-type distribution:")
    for k, v in r["task_types"].items():
        print(f"    {k:<20} {v:>3}")
    print()
    print("  Expected-intent distribution:")
    for k, v in r["expected_intents"].items():
        print(f"    {k:<20} {v:>3}")
    print()
    print("  Verification status:")
    for k, v in r["verification_statuses"].items():
        print(f"    {k:<20} {v:>3}")
    print()
    print("  Split distribution:")
    for k, v in sorted(r["splits"].items()):
        print(f"    {k:<10} {v:>3}")
    print()
    print("  Answerable distribution:")
    for k, v in sorted(r["answerable"].items()):
        print(f"    {k:<10} {v:>3}")
    print()
    print("  Provenance status (Phase 3C):")
    for k, v in sorted(r.get("provenance_statuses", {}).items()):
        print(f"    {k:<20} {v:>3}")
    si = r.get("split_invariants", {})
    print()
    print("  Split invariants (Phase 3C):")
    print(f"    dev:  {si.get('dev_ans','?')} answerable + {si.get('dev_no','?')} "
          f"no-answer = {si.get('dev_total','?')}")
    print(f"    test: {si.get('test_ans','?')} answerable + {si.get('test_no','?')} "
          f"no-answer = {si.get('test_total','?')}")
    print()
    print("  expected_intent vs router_prediction (Phase 3C diagnostic):")
    print(f"    Disagreements: {r.get('intent_disagree_count','?')} / {r['n_total']} "
          f"({r.get('intent_disagree_pct','?')}%)")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate benchmark/candidates.jsonl against corpus manifest"
    )
    parser.add_argument("--candidates", type=Path, default=DEFAULT_CANDIDATES)
    parser.add_argument("--manifest",   type=Path, default=DEFAULT_MANIFEST)
    args = parser.parse_args(argv)

    result = audit(args.candidates, args.manifest)
    return 0 if result["n_errors"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
