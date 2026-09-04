"""
Reusable retrieval evaluation metrics for the India Legal AI benchmark.

Phase 3B:
- Hit@k and MRR now use EXACT (act, section) identity matching.
  IPC §302 must NOT count as a hit for BNS §302.
- Multiple expected_targets: any target matching a result row counts.
- Latency stats: cold/warm, p50/p95.
- Breakdown reporting by legal_domain, task_type, difficulty, answerable.
"""
from __future__ import annotations

import re
import statistics
from collections import defaultdict
from typing import Any, Sequence


# ─── Exact target matching (Phase 3B) ────────────────────────────────────────

def _normalise_section(sec: str) -> str:
    """Lower-case, strip whitespace; do NOT strip the Act prefix."""
    return sec.strip().lower()


def _exact_target_match(result_metadata: dict, target: dict) -> bool:
    """
    Return True iff the retrieval result matches the target EXACTLY.

    Both act and section must match.  IPC §302 ≠ BNS §302.

    Args:
        result_metadata: dict with at least 'code' and 'section' keys.
        target: {act, section, ...} dict from expected_targets.
    """
    result_act = _normalise_section(str(result_metadata.get("code", "")))
    result_sec = _normalise_section(str(result_metadata.get("section", "")))
    target_act = _normalise_section(str(target.get("act", "")))
    target_sec = _normalise_section(str(target.get("section", "")))
    return result_act == target_act and result_sec == target_sec


def _word_boundary_match(section: str, expected: str) -> bool:
    """
    LEGACY helper (kept for backward-compat with old format).
    Prefer _exact_target_match for new benchmark records.

    True if `expected` appears as a whole word in `section`.
    Prevents '302' matching '302A' or '30' matching '302'.
    """
    if not expected:
        return False
    return bool(re.search(r'\b' + re.escape(expected.strip()) + r'\b', section))


# ─── Result-level helpers ─────────────────────────────────────────────────────

def _any_target_in_result(result: dict, expected_targets: list[dict]) -> bool:
    """
    Return True if *any* expected target matches the retrieval result.

    Works with Phase 3B expected_targets list format.
    """
    meta = result.get("metadata", {})
    for target in expected_targets:
        if _exact_target_match(meta, target):
            return True
    return False


def _legacy_section_in_result(result: dict, expected_sections: list[str]) -> bool:
    """
    Legacy (Phase 3A) format: check section-number only.
    Retained for legacy_21 adapter; prefer _any_target_in_result.
    """
    result_sec = str(result.get("metadata", {}).get("section", ""))
    for exp in expected_sections:
        if _word_boundary_match(result_sec, exp):
            return True
    return False


def rank_of_correct(
    results: list[dict],
    expected_targets: list[dict],
    *,
    legacy_sections: list[str] | None = None,
) -> int | None:
    """
    Return the 1-based rank of the first correct result, or None.

    Uses exact (act, section) matching if expected_targets is non-empty.
    Falls back to legacy word-boundary section matching if both targets
    is empty AND legacy_sections is provided.
    """
    use_exact = bool(expected_targets)
    for rank, res in enumerate(results, 1):
        if use_exact:
            if _any_target_in_result(res, expected_targets):
                return rank
        elif legacy_sections:
            if _legacy_section_in_result(res, legacy_sections):
                return rank
    return None


# ─── Core metric functions ────────────────────────────────────────────────────

def compute_hit_at_k(
    ranked_results_list: list[list[dict]],
    expected_targets_list: list[list[dict]],
    k: int,
) -> float:
    """
    Compute Hit@k over all queries.

    A query is a "hit" at rank k if any expected target appears in the
    top-k results with exact (act, section) identity matching.

    Args:
        ranked_results_list:   list of per-query ranked retrieval results.
        expected_targets_list: list of per-query expected_targets lists.
        k:                     cut-off rank.

    Returns:
        Hit@k in [0.0, 1.0].  Returns 0.0 for an empty list.
    """
    if not ranked_results_list:
        return 0.0
    hits = 0
    for results, targets in zip(ranked_results_list, expected_targets_list):
        top_k = results[:k]
        if any(_any_target_in_result(r, targets) for r in top_k):
            hits += 1
    return hits / len(ranked_results_list)


def compute_mrr(
    ranked_results_list: list[list[dict]],
    expected_targets_list: list[list[dict]],
    max_rank: int = 20,
) -> float:
    """
    Mean Reciprocal Rank (MRR).

    Considers only answerable queries.  Returns 0.0 if none found.
    """
    rr_values: list[float] = []
    for results, targets in zip(ranked_results_list, expected_targets_list):
        if not targets:          # skip no-answer / answerable=False
            continue
        r = rank_of_correct(results[:max_rank], targets)
        rr_values.append(1.0 / r if r is not None else 0.0)
    return statistics.mean(rr_values) if rr_values else 0.0


def compute_mean_rank(
    ranked_results_list: list[list[dict]],
    expected_targets_list: list[list[dict]],
    max_rank: int = 20,
) -> float | None:
    """
    Mean rank of the first correct result, considering only successful queries.

    Returns None when no query has a correct result within max_rank.
    """
    ranks: list[int] = []
    for results, targets in zip(ranked_results_list, expected_targets_list):
        if not targets:
            continue
        r = rank_of_correct(results[:max_rank], targets)
        if r is not None:
            ranks.append(r)
    return statistics.mean(ranks) if ranks else None


# ─── Latency statistics ───────────────────────────────────────────────────────

def latency_stats(
    latency_ms: list[float],
    *,
    cold_count: int = 1,
) -> dict[str, Any]:
    """
    Compute latency statistics distinguishing cold-start from warm queries.

    Args:
        latency_ms:  list of per-query latencies in milliseconds.
        cold_count:  number of leading queries treated as cold start.
                     Defaults to 1 (first query only).

    Returns:
        dict with keys:
          cold_ms:   cold-start latencies
          warm_ms:   warm-query latencies
          n_cold:    count of cold queries
          n_warm:    count of warm queries
          warm_p50:  median warm latency (ms)
          warm_p95:  95th percentile warm latency (ms)
          overall_p50, overall_p95
    """
    if not latency_ms:
        return {
            "cold_ms": [], "warm_ms": [], "n_cold": 0, "n_warm": 0,
            "warm_p50": None, "warm_p95": None,
            "overall_p50": None, "overall_p95": None,
        }

    cold = latency_ms[:cold_count]
    warm = latency_ms[cold_count:]

    def _p50(xs: list[float]) -> float | None:
        return statistics.median(xs) if xs else None

    def _p95(xs: list[float]) -> float | None:
        if not xs:
            return None
        k = max(0, int(len(xs) * 0.95) - 1)
        return sorted(xs)[k]

    return {
        "cold_ms":    cold,
        "warm_ms":    warm,
        "n_cold":     len(cold),
        "n_warm":     len(warm),
        "warm_p50":   _p50(warm),
        "warm_p95":   _p95(warm),
        "overall_p50": _p50(latency_ms),
        "overall_p95": _p95(latency_ms),
    }


# ─── Summary and breakdown ────────────────────────────────────────────────────

def compute_summary(
    ranked_results_list: list[list[dict]],
    expected_targets_list: list[list[dict]],
    latency_ms: list[float] | None = None,
    *,
    cold_count: int = 1,
) -> dict[str, Any]:
    """
    Compute overall evaluation summary metrics.

    Returns Hit@1, Hit@3, Hit@5, MRR, mean_rank, and optionally latency.
    """
    summary: dict[str, Any] = {
        "n_queries": len(ranked_results_list),
        "hit@1":     compute_hit_at_k(ranked_results_list, expected_targets_list, 1),
        "hit@3":     compute_hit_at_k(ranked_results_list, expected_targets_list, 3),
        "hit@5":     compute_hit_at_k(ranked_results_list, expected_targets_list, 5),
        "mrr":       compute_mrr(ranked_results_list, expected_targets_list),
        "mean_rank": compute_mean_rank(ranked_results_list, expected_targets_list),
    }
    if latency_ms:
        summary["latency"] = latency_stats(latency_ms, cold_count=cold_count)
    return summary


def compute_breakdown(
    records: list[dict],
    ranked_results_list: list[list[dict]],
    *,
    by: str = "legal_domain",
) -> dict[str, dict]:
    """
    Compute per-subgroup Hit@1/3/5, MRR, and n.

    Args:
        records:             benchmark record dicts (same order as results).
        ranked_results_list: per-query retrieval results.
        by:                  field to group by (legal_domain, task_type,
                             difficulty, answerable).

    Returns:
        Dict mapping subgroup value → metrics dict.
        Subgroups with n < 3 are flagged as 'exploratory'.
    """
    groups: dict[str, tuple[list, list]] = defaultdict(lambda: ([], []))
    for rec, results in zip(records, ranked_results_list):
        key = str(rec.get(by, "unknown"))
        targets = rec.get("expected_targets", [])
        groups[key][0].append(results)
        groups[key][1].append(targets)

    breakdown: dict[str, dict] = {}
    for key, (rlist, tlist) in sorted(groups.items()):
        n = len(rlist)
        metrics: dict[str, Any] = {
            "n":           n,
            "exploratory": n < 5,
        }
        if n >= 1:
            metrics["hit@1"] = compute_hit_at_k(rlist, tlist, 1)
            metrics["hit@3"] = compute_hit_at_k(rlist, tlist, 3)
            metrics["hit@5"] = compute_hit_at_k(rlist, tlist, 5)
            metrics["mrr"]   = compute_mrr(rlist, tlist)
        breakdown[key] = metrics
    return breakdown


# ─── No-answer placeholder ───────────────────────────────────────────────────

def ndcg_placeholder() -> str:
    """
    nDCG is not implemented.

    It is reserved for when graded relevance labels are available.
    The current benchmark uses binary relevance only.
    """
    return "nDCG: not implemented (reserved for graded relevance)"
