"""
Hybrid retrieval via Reciprocal Rank Fusion (RRF).

RRF_score(d) = sum_i  1 / (k + rank_i(d))
"""
from __future__ import annotations

from typing import Sequence


def reciprocal_rank_fusion(
    rankings: Sequence[Sequence[dict]],
    *,
    k: int = 60,
    weights: Sequence[float] | None = None,
    top_k: int = 10,
) -> list[dict]:
    """
    Fuse multiple ranked lists with Reciprocal Rank Fusion.

    Prefer chunk_id for identity; fall back to (code, section).
    """
    if weights is None:
        weights = [1.0] * len(rankings)
    if len(weights) != len(rankings):
        raise ValueError("weights length must match rankings length")

    def _key(item: dict) -> str:
        cid = item.get("chunk_id") or item.get("id")
        if cid:
            return f"id:{cid}"
        return f"as:{item.get('code', '')}|{item.get('section', '')}"

    fused: dict[str, dict] = {}
    for list_i, (ranking, w) in enumerate(zip(rankings, weights)):
        for rank, item in enumerate(ranking, start=1):
            key = _key(item)
            if key not in fused:
                fused[key] = {
                    "code": item.get("code", ""),
                    "section": item.get("section", ""),
                    "title": item.get("title", ""),
                    "text": item.get("text", ""),
                    "chunk_id": item.get("chunk_id") or item.get("id") or "",
                    "source": "hybrid_rrf",
                    "rrf_score": 0.0,
                    "dense_rank": None,
                    "dense_score": None,
                    "bm25_rank": None,
                    "bm25_score": None,
                }
            entry = fused[key]
            entry["rrf_score"] += float(w) * (1.0 / (k + rank))
            if not entry.get("text") and item.get("text"):
                entry["text"] = item["text"]
            if not entry.get("title") and item.get("title"):
                entry["title"] = item["title"]
            if not entry.get("chunk_id") and (item.get("chunk_id") or item.get("id")):
                entry["chunk_id"] = item.get("chunk_id") or item.get("id")

            src = (item.get("source") or "").lower()
            if "bm25" in src or item.get("bm25_rank") is not None:
                entry["bm25_rank"] = item.get("bm25_rank", rank)
                entry["bm25_score"] = item.get("bm25_score", item.get("score"))
            elif "dense" in src or "semantic" in src or item.get("dense_rank") is not None:
                entry["dense_rank"] = item.get("dense_rank", rank)
                entry["dense_score"] = item.get("dense_score", item.get("score"))
            else:
                if list_i == 0:
                    entry["dense_rank"] = entry["dense_rank"] or rank
                    if entry["dense_score"] is None:
                        entry["dense_score"] = item.get("score")
                elif list_i == 1:
                    entry["bm25_rank"] = entry["bm25_rank"] or rank
                    if entry["bm25_score"] is None:
                        entry["bm25_score"] = item.get("score")

    ranked = sorted(
        fused.values(),
        key=lambda x: (-float(x["rrf_score"]), str(x.get("chunk_id", ""))),
    )[:top_k]
    for i, item in enumerate(ranked, start=1):
        item["final_rank"] = i
        item["score"] = float(item["rrf_score"])
    return ranked


def retrieve_hybrid(
    question: str,
    *,
    top_k: int = 10,
    rrf_k: int = 60,
    dense_depth: int = 50,
    bm25_depth: int = 50,
    dense_weight: float = 1.0,
    bm25_weight: float = 1.0,
    bm25_k1: float = 1.5,
    bm25_b: float = 0.75,
) -> list[dict]:
    """Hybrid dense + BM25 retrieval with RRF fusion."""
    from legal_ai.retrieval.dense import retrieve_dense
    from legal_ai.retrieval.bm25 import retrieve_bm25

    dense_hits = retrieve_dense(question, top_k=dense_depth, apply_threshold=False)
    bm25_hits = retrieve_bm25(question, top_k=bm25_depth, k1=bm25_k1, b=bm25_b)
    return reciprocal_rank_fusion(
        [dense_hits, bm25_hits],
        k=rrf_k,
        weights=[dense_weight, bm25_weight],
        top_k=top_k,
    )
