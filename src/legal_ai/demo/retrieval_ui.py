"""
Frozen retrieval wrappers for the public demo.

Always reads parameters from results/final_retrieval_config_v0.9.json.
UI code must not pass alternate RRF/BM25/depth values.
"""
from __future__ import annotations

from typing import Any

from legal_ai.demo.helpers import (
    assert_params_match_freeze,
    format_hit_row,
    frozen_hybrid_params,
    load_frozen_config,
)


def run_hybrid_search(query: str, *, display_top_k: int = 5) -> list[dict[str, Any]]:
    """Canonical Hybrid RRF search using frozen Phase 5 parameters."""
    cfg = load_frozen_config()
    params = frozen_hybrid_params(cfg)
    assert_params_match_freeze(params, cfg)

    from legal_ai.retrieval.hybrid import retrieve_hybrid

    hits = retrieve_hybrid(
        query,
        top_k=max(display_top_k, int(params["top_k"])),
        rrf_k=params["rrf_k"],
        dense_depth=params["dense_depth"],
        bm25_depth=params["bm25_depth"],
        dense_weight=params["dense_weight"],
        bm25_weight=params["bm25_weight"],
        bm25_k1=params["bm25_k1"],
        bm25_b=params["bm25_b"],
    )
    return [format_hit_row(h, rank=i) for i, h in enumerate(hits[:display_top_k], start=1)]


def run_dense_search(query: str, *, display_top_k: int = 5) -> list[dict[str, Any]]:
    """Dense-only ranking for Compare tab (depth from freeze; no threshold)."""
    cfg = load_frozen_config()
    params = frozen_hybrid_params(cfg)
    from legal_ai.retrieval.dense import retrieve_dense

    hits = retrieve_dense(
        query,
        top_k=max(display_top_k, int(params["dense_depth"])),
        apply_threshold=False,
    )
    return [format_hit_row(h, rank=i) for i, h in enumerate(hits[:display_top_k], start=1)]


def run_bm25_search(query: str, *, display_top_k: int = 5) -> list[dict[str, Any]]:
    """BM25-only ranking for Compare tab using frozen k1/b."""
    cfg = load_frozen_config()
    params = frozen_hybrid_params(cfg)
    from legal_ai.retrieval.bm25 import retrieve_bm25

    hits = retrieve_bm25(
        query,
        top_k=max(display_top_k, int(params["bm25_depth"])),
        k1=params["bm25_k1"],
        b=params["bm25_b"],
    )
    return [format_hit_row(h, rank=i) for i, h in enumerate(hits[:display_top_k], start=1)]


def compare_retrievers(query: str, *, display_top_k: int = 5) -> dict[str, list[dict[str, Any]]]:
    return {
        "dense": run_dense_search(query, display_top_k=display_top_k),
        "bm25": run_bm25_search(query, display_top_k=display_top_k),
        "hybrid": run_hybrid_search(query, display_top_k=display_top_k),
    }


def detect_intent_label(query: str) -> tuple[str, str]:
    """Return (raw_intent, display_label). Not ground truth."""
    from legal_ai.intents.classifier import parse_intent
    from legal_ai.demo.helpers import display_intent

    intent, _topic = parse_intent(query)
    return intent, display_intent(intent)
