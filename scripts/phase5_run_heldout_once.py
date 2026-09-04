"""
Phase 5: ONE-SHOT held-out evaluation of the frozen hybrid configuration.

Reads results/final_retrieval_config_v0.9.json and evaluates once on
benchmark/test_v0.9.jsonl. Does not tune afterward.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from legal_ai.evaluation.runner import (
    load_benchmark,
    make_retriever,
    run_retrieval_eval,
    save_result,
)

CONFIG = ROOT / "results" / "final_retrieval_config_v0.9.json"
TEST = ROOT / "benchmark" / "test_v0.9.jsonl"
OUT = ROOT / "results" / "test_final_v0.9.json"
ERR = ROOT / "results" / "test_error_analysis_v0.9.json"


def classify_failure(query: str, expected: list[dict], top: list[dict]) -> str:
    """Heuristic failure labels — analysis only, no tuning."""
    if not top:
        return "LEXICAL_MISS"
    exp_acts = {t["act"] for t in expected}
    exp_secs = {str(t["section"]) for t in expected}
    top_acts = {r.get("code") for r in top}
    top_secs = {str(r.get("section")) for r in top}

    if exp_acts & top_acts:
        # right act present but wrong section(s)
        nearby = False
        for t in expected:
            try:
                ti = int("".join(ch for ch in str(t["section"]) if ch.isdigit()) or "0")
            except ValueError:
                ti = 0
            for s in top_secs:
                try:
                    si = int("".join(ch for ch in s if ch.isdigit()) or "0")
                except ValueError:
                    si = 0
                if ti and si and abs(ti - si) <= 5:
                    nearby = True
        if nearby:
            return "WRONG_NEARBY_SECTION"
        return "RIGHT_ACT_WRONG_SECTION"

    q = query.lower()
    if " and " in q or "compare" in q or "versus" in q or " vs " in q:
        return "CROSS_REFERENCE_FAILURE"

    # If BM25 would likely miss (query is colloquial) vs dense
    legalish = any(
        w in q for w in ("section", "ipc", "act", "punishment", "offence", "article")
    )
    if not legalish:
        return "SEMANTIC_MISS"

    # Title/text corruption hints in retrieved titles
    for r in top[:3]:
        title = (r.get("title") or "")
        if title.lower().startswith(("ins.", "subs.", "rep.")):
            return "CORPUS_EXTRACTION_NOISE"

    if len(expected) > 1:
        return "AMBIGUOUS_QUERY"

    return "OTHER"


def main() -> None:
    if not CONFIG.exists():
        raise SystemExit("Frozen config missing — refuse to run test.")
    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    if not cfg.get("frozen"):
        raise SystemExit("Config not marked frozen.")

    params = dict(cfg["parameters"])
    params["top_k"] = int(params.get("top_k", 10))
    params["eval_top_k"] = 5
    # Map frozen keys into make_retriever
    retrieve = make_retriever("hybrid_rrf", params)

    records = load_benchmark(TEST)
    result = run_retrieval_eval(
        records,
        retrieve,
        top_k=5,
        system_name="hybrid_rrf_frozen",
        config={
            "benchmark_version": cfg["benchmark_version"],
            "corpus_content_sha256": cfg["corpus_content_sha256"],
            "selected_architecture": cfg["selected_architecture"],
            "parameters": cfg["parameters"],
            "split": "test",
            "benchmark_path": str(TEST.as_posix()),
            "one_shot": True,
        },
    )
    save_result(OUT, result)

    # Error analysis on answerable misses @5
    failures = []
    for q in result["per_query"]:
        if q.get("hit_at_5"):
            continue
        # reload top from stored summary
        failures.append({
            "id": q["id"],
            "query": q["query"],
            "expected_targets": q["expected_targets"],
            "rank": q.get("rank"),
            "top_results": q.get("top_results"),
            "label": classify_failure(
                q["query"],
                q["expected_targets"],
                q.get("top_results") or [],
            ),
            "legal_domain": q.get("legal_domain"),
            "task_type": q.get("task_type"),
            "difficulty": q.get("difficulty"),
        })

    from collections import Counter
    label_counts = Counter(f["label"] for f in failures)
    analysis = {
        "n_answerable": result["n_answerable_evaluated"],
        "n_failures_at_5": len(failures),
        "label_counts": dict(label_counts),
        "failures": failures,
        "no_answer_handling": {
            "n_no_answer": result["n_no_answer_excluded"],
            "ids": result["no_answer_ids"],
            "scoring": (
                "Not scored as abstention accuracy. No abstention rule was "
                "frozen before the test run. Reported as challenge subset only."
            ),
        },
        "metrics_answerable": result["metrics"],
        "latency_ms": result["latency_ms"],
    }
    save_result(ERR, analysis)

    m = result["metrics"]
    print("=== HELD-OUT TEST (ONE SHOT) ===")
    print(f"Hit@1={m['hit_at_1']} Hit@3={m['hit_at_3']} Hit@5={m['hit_at_5']} MRR={m['mrr']}")
    print(f"Failures@5={len(failures)} labels={dict(label_counts)}")
    print(f"Wrote {OUT}")
    print(f"Wrote {ERR}")


if __name__ == "__main__":
    main()
