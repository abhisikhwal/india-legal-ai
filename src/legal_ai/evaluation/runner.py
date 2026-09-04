"""
Canonical retrieval evaluation runner (Phase 5).

Supports dense / BM25 / hybrid backends against benchmark JSONL.
Scores answerable queries with exact (act, section) Hit@k and MRR.
No-answer queries are reported separately (abstention not calibrated).
"""
from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from legal_ai.evaluation.metrics import (
    compute_hit_at_k,
    compute_mrr,
    latency_stats,
    rank_of_correct,
    compute_breakdown,
)


RetrieverFn = Callable[[str], list[dict]]


def load_benchmark(path: Path | str) -> list[dict]:
    rows = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def results_to_metric_format(hits: list[dict]) -> list[dict]:
    """Convert retriever hits to metrics.py expected shape."""
    out = []
    for h in hits:
        out.append({
            "metadata": {
                "code": h.get("code", ""),
                "section": h.get("section", ""),
                "title": h.get("title", ""),
                "chunk_id": h.get("chunk_id", ""),
            },
            "score": h.get("score"),
            "source": h.get("source"),
            "dense_rank": h.get("dense_rank"),
            "dense_score": h.get("dense_score"),
            "bm25_rank": h.get("bm25_rank"),
            "bm25_score": h.get("bm25_score"),
            "rrf_score": h.get("rrf_score"),
            "final_rank": h.get("final_rank"),
        })
    return out


def run_retrieval_eval(
    records: list[dict],
    retrieve_fn: RetrieverFn,
    *,
    top_k: int = 5,
    system_name: str = "dense",
    config: dict[str, Any] | None = None,
    answerable_only_metrics: bool = True,
) -> dict[str, Any]:
    """
    Evaluate a retriever on benchmark records.

    Metrics are computed on answerable records when answerable_only_metrics=True.
    """
    answerable = [r for r in records if r.get("answerable")]
    no_answer = [r for r in records if not r.get("answerable")]

    eval_set = answerable if answerable_only_metrics else records

    ranked_lists: list[list[dict]] = []
    targets_lists: list[list[dict]] = []
    latencies: list[float] = []
    per_query: list[dict] = []

    for rec in eval_set:
        t0 = time.perf_counter()
        hits = retrieve_fn(rec["query"])
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        latencies.append(elapsed_ms)

        metric_hits = results_to_metric_format(hits[:top_k] if top_k else hits)
        # Keep deeper list for rank_of_correct up to max(top_k, 20)
        deep = results_to_metric_format(hits)
        targets = rec.get("expected_targets") or []
        ranked_lists.append(deep)
        targets_lists.append(targets)

        rank = rank_of_correct(deep, targets)
        per_query.append({
            "id": rec["id"],
            "query": rec["query"],
            "answerable": bool(rec.get("answerable")),
            "legal_domain": rec.get("legal_domain"),
            "task_type": rec.get("task_type"),
            "difficulty": rec.get("difficulty"),
            "expected_targets": [
                {"act": t.get("act"), "section": t.get("section")} for t in targets
            ],
            "rank": rank,
            "hit_at_1": rank is not None and rank <= 1,
            "hit_at_3": rank is not None and rank <= 3,
            "hit_at_5": rank is not None and rank <= 5,
            "latency_ms": round(elapsed_ms, 3),
            "top_results": [
                {
                    "code": h.get("code"),
                    "section": h.get("section"),
                    "chunk_id": h.get("chunk_id"),
                    "score": h.get("score"),
                    "dense_rank": h.get("dense_rank"),
                    "bm25_rank": h.get("bm25_rank"),
                    "rrf_score": h.get("rrf_score"),
                }
                for h in hits[:5]
            ],
        })

    hit1 = compute_hit_at_k(ranked_lists, targets_lists, 1)
    hit3 = compute_hit_at_k(ranked_lists, targets_lists, 3)
    hit5 = compute_hit_at_k(ranked_lists, targets_lists, 5)
    mrr = compute_mrr(ranked_lists, targets_lists, max_rank=max(top_k, 20))
    lat = latency_stats(latencies, cold_count=1)

    breakdown = {}
    try:
        breakdown = {
            "by_legal_domain": compute_breakdown(eval_set, ranked_lists, by="legal_domain"),
            "by_task_type": compute_breakdown(eval_set, ranked_lists, by="task_type"),
            "by_difficulty": compute_breakdown(eval_set, ranked_lists, by="difficulty"),
        }
    except Exception:
        breakdown = {}

    return {
        "system": system_name,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "n_records_total": len(records),
        "n_answerable_evaluated": len(eval_set),
        "n_no_answer_excluded": len(no_answer),
        "top_k": top_k,
        "metrics": {
            "hit_at_1": round(hit1, 4),
            "hit_at_3": round(hit3, 4),
            "hit_at_5": round(hit5, 4),
            "mrr": round(mrr, 4),
        },
        "latency_ms": {
            "overall_p50": lat.get("overall_p50"),
            "overall_p95": lat.get("overall_p95"),
            "warm_p50": lat.get("warm_p50"),
            "warm_p95": lat.get("warm_p95"),
            "cold_ms": lat.get("cold_ms"),
        },
        "breakdown": breakdown,
        "config": config or {},
        "no_answer_ids": [r["id"] for r in no_answer],
        "per_query": per_query,
    }


def save_result(path: Path | str, payload: dict) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def make_retriever(system: str, params: dict[str, Any]) -> RetrieverFn:
    """Factory for named retrieval systems used in the bake-off."""
    top_k = int(params.get("top_k", 10))

    if system == "dense":
        from legal_ai.retrieval.dense import retrieve_dense
        apply_threshold = bool(params.get("apply_threshold", False))

        def _dense(q: str) -> list[dict]:
            return retrieve_dense(q, top_k=top_k, apply_threshold=apply_threshold)

        return _dense

    if system == "bm25":
        from legal_ai.retrieval.bm25 import retrieve_bm25
        k1 = float(params.get("bm25_k1", 1.5))
        b = float(params.get("bm25_b", 0.75))

        def _bm25(q: str) -> list[dict]:
            return retrieve_bm25(q, top_k=top_k, k1=k1, b=b)

        return _bm25

    if system == "hybrid_rrf":
        from legal_ai.retrieval.hybrid import retrieve_hybrid

        def _hybrid(q: str) -> list[dict]:
            return retrieve_hybrid(
                q,
                top_k=top_k,
                rrf_k=int(params.get("rrf_k", 60)),
                dense_depth=int(params.get("dense_depth", 50)),
                bm25_depth=int(params.get("bm25_depth", 50)),
                dense_weight=float(params.get("dense_weight", 1.0)),
                bm25_weight=float(params.get("bm25_weight", 1.0)),
                bm25_k1=float(params.get("bm25_k1", 1.5)),
                bm25_b=float(params.get("bm25_b", 0.75)),
            )

        return _hybrid

    raise ValueError(f"Unknown system: {system}")
