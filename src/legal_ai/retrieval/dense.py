"""
Dense (embedding) retrieval helpers for evaluation and hybrid fusion.

Keeps the production ``retrieve_statutes`` path unchanged while exposing a
rank-oriented API that returns chunk_id and optional threshold bypass.
"""
from __future__ import annotations

from legal_ai.config import MAX_COSINE_DISTANCE, DEFAULT_TOP_K


def retrieve_dense(
    question: str,
    top_k: int = DEFAULT_TOP_K,
    *,
    apply_threshold: bool = False,
    max_distance: float | None = None,
) -> list[dict]:
    """
    Dense cosine ranking against the canonical Chroma collection.

    For bake-off / Hit@k evaluation, ``apply_threshold=False`` (default here)
    returns the top_k nearest neighbours by cosine distance so ranking metrics
    are comparable across systems.

    Production ``retrieve_statutes`` still applies MAX_COSINE_DISTANCE on the
    dense-only fallback path.
    """
    # Look up lazily so tests can patch legal_ai.retrieval.engine._get_*
    from legal_ai.retrieval import engine as _engine

    vectorstore = _engine._get_vectorstore()
    embedder = _engine._get_embedder()
    query_vec = embedder.encode([question], convert_to_numpy=True)[0]
    if hasattr(query_vec, "tolist"):
        query_list = query_vec.tolist()
    else:
        query_list = list(query_vec)

    results = vectorstore.query(
        query_embeddings=[query_list],
        n_results=top_k,
        include=["metadatas", "documents", "distances"],
    )
    if not results or not results.get("documents") or not results["documents"][0]:
        return []

    ids = (results.get("ids") or [[]])[0]
    docs = results["documents"][0]
    metas = results["metadatas"][0]
    dists = results["distances"][0]
    threshold = max_distance if max_distance is not None else MAX_COSINE_DISTANCE

    rows: list[dict] = []
    for rank, (doc_id, doc, meta, dist) in enumerate(
        zip(ids, docs, metas, dists), start=1
    ):
        if apply_threshold and dist > threshold:
            continue
        meta = meta or {}
        rows.append({
            "code": meta.get("code", ""),
            "section": meta.get("section", ""),
            "title": meta.get("title", ""),
            "text": doc,
            "chunk_id": doc_id,
            "source": "dense",
            "dense_score": round(1.0 - float(dist), 6),
            "dense_rank": rank,
            "score": round(1.0 - float(dist), 6),
            "distance": float(dist),
        })
    return rows
