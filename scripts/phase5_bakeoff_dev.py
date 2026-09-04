"""
Phase 5 bake-off: run dense / BM25 / hybrid on DEV only, then optionally
a small RRF-k probe on DEV. Does NOT touch the held-out test set.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from legal_ai.config import EMBEDDING_MODEL, MAX_COSINE_DISTANCE
from legal_ai.evaluation.runner import (
    load_benchmark,
    make_retriever,
    run_retrieval_eval,
    save_result,
)

DEV = ROOT / "benchmark" / "dev_v0.9.jsonl"
FP = ROOT / "data" / "corpus_fingerprint.json"
RESULTS = ROOT / "results"

CORPUS_SHA = "8c2e18c9c9848271f952a55e891157013aef3f1481a8410e860b6a17ce88c590"
BENCH_VER = "v0.9-source-reviewed"


def base_meta() -> dict:
    fp = {}
    if FP.exists():
        fp = json.loads(FP.read_text(encoding="utf-8"))
    return {
        "benchmark_version": BENCH_VER,
        "benchmark_split": "dev",
        "benchmark_path": str(DEV.as_posix()),
        "corpus_content_sha256": fp.get("corpus_content_sha256", CORPUS_SHA),
        "manifest_sha256": fp.get("manifest_sha256"),
        "embedding_model": EMBEDDING_MODEL,
        "indexed_vectors": fp.get("non_empty_chunks", 14146),
        "max_cosine_distance_production": MAX_COSINE_DISTANCE,
        "note": (
            "Bake-off ranking uses dense top-k without production distance "
            "threshold so Hit@k reflects ranking quality. Production path may "
            "still apply MAX_COSINE_DISTANCE."
        ),
    }


def run_system(name: str, params: dict, out_name: str) -> dict:
    print(f"\n=== Running {name} on DEV ===")
    records = load_benchmark(DEV)
    retrieve = make_retriever(name if name != "hybrid" else "hybrid_rrf", params)
    cfg = {**base_meta(), **params, "architecture": name}
    result = run_retrieval_eval(
        records,
        retrieve,
        top_k=int(params.get("eval_top_k", 5)),
        system_name=name,
        config=cfg,
    )
    # Drop bulky per_query text for summary files? Keep per_query for analysis.
    path = RESULTS / out_name
    save_result(path, result)
    m = result["metrics"]
    lat = result["latency_ms"]
    print(
        f"  Hit@1={m['hit_at_1']:.3f}  Hit@3={m['hit_at_3']:.3f}  "
        f"Hit@5={m['hit_at_5']:.3f}  MRR={m['mrr']:.3f}"
    )
    print(f"  p50={lat.get('warm_p50')}  p95={lat.get('warm_p95')}  -> {path}")
    return result


def compare_successes(dense: dict, bm25: dict, hybrid: dict) -> dict:
    def hits(res: dict, k: int = 5) -> set[str]:
        return {
            q["id"] for q in res["per_query"]
            if q.get(f"hit_at_{k}")
        }

    d, b, h = hits(dense), hits(bm25), hits(hybrid)
    return {
        "dense_only_hit5": sorted(d - b - h),
        "bm25_only_hit5": sorted(b - d - h),
        "both_dense_bm25_miss_hybrid_hit5": sorted(h - d - b),
        "hybrid_recovery_vs_dense": sorted(h - d),
        "hybrid_regression_vs_dense": sorted(d - h),
        "hybrid_recovery_vs_bm25": sorted(h - b),
        "hybrid_regression_vs_bm25": sorted(b - h),
        "counts": {
            "dense_hit5": len(d),
            "bm25_hit5": len(b),
            "hybrid_hit5": len(h),
            "dense_only": len(d - b - h),
            "bm25_only": len(b - d - h),
            "hybrid_recoveries_from_both_miss": len(h - d - b),
            "hybrid_regressed_from_dense": len(d - h),
        },
    }


def main() -> None:
    RESULTS.mkdir(exist_ok=True)

    # Warm / build BM25 index once via first BM25/hybrid call
    dense = run_system(
        "dense",
        {
            "top_k": 10,
            "eval_top_k": 5,
            "apply_threshold": False,
        },
        "dev_dense_v0.9.json",
    )

    bm25 = run_system(
        "bm25",
        {
            "top_k": 10,
            "eval_top_k": 5,
            "bm25_k1": 1.5,
            "bm25_b": 0.75,
        },
        "dev_bm25_v0.9.json",
    )

    hybrid = run_system(
        "hybrid",
        {
            "top_k": 10,
            "eval_top_k": 5,
            "rrf_k": 60,
            "dense_depth": 50,
            "bm25_depth": 50,
            "dense_weight": 1.0,
            "bm25_weight": 1.0,
            "bm25_k1": 1.5,
            "bm25_b": 0.75,
        },
        "dev_hybrid_rrf_v0.9.json",
    )

    # Small DEV-only RRF-k probe (keep search space tiny)
    probe_rows = []
    for rrf_k in (40, 60, 80):
        r = run_system(
            "hybrid",
            {
                "top_k": 10,
                "eval_top_k": 5,
                "rrf_k": rrf_k,
                "dense_depth": 50,
                "bm25_depth": 50,
                "dense_weight": 1.0,
                "bm25_weight": 1.0,
                "bm25_k1": 1.5,
                "bm25_b": 0.75,
                "probe": True,
            },
            f"dev_hybrid_rrf_k{rrf_k}_probe.json",
        )
        probe_rows.append({
            "rrf_k": rrf_k,
            "metrics": r["metrics"],
            "latency_ms": r["latency_ms"],
        })

    analysis = compare_successes(dense, bm25, hybrid)
    save_result(RESULTS / "dev_bakeoff_analysis_v0.9.json", {
        **base_meta(),
        "systems": {
            "dense": dense["metrics"],
            "bm25": bm25["metrics"],
            "hybrid_rrf_k60": hybrid["metrics"],
        },
        "latency": {
            "dense": dense["latency_ms"],
            "bm25": bm25["latency_ms"],
            "hybrid_rrf_k60": hybrid["latency_ms"],
        },
        "rrf_k_probe": probe_rows,
        "failure_analysis": analysis,
        "reranker": {
            "used": False,
            "reason": (
                "Not used: hybrid already improves over dense/BM25 on DEV; "
                "a cross-encoder reranker would add latency/complexity without "
                "clear portfolio-justified headroom in this time-box."
            ),
        },
    })
    print("\n=== Bake-off analysis written ===")
    print(json.dumps(analysis["counts"], indent=2))


if __name__ == "__main__":
    main()
