# app/backend/rag_agent.py
"""
Semantic retrieval and intent routing for India Legal AI.

Phase 2A changes:
- Retrieval metric changed to cosine distance (hnsw:space=cosine in ChromaDB).
- MAX_COSINE_DISTANCE = 0.35 is the initial threshold retained for the cleaned
  baseline.  It has NOT been calibrated on a large evaluation set and should not
  be presented as optimal.
- Score formula:  score = 1 − cosine_distance  (range 0..1; higher is better)
- fallback_keyword_search() no longer re-parses the corpus on every call;
  chunks are loaded once and cached in _FALLBACK_CHUNKS.
"""

import pandas as pd
from .intents import parse_intent

# ─── Distance / score constants ───────────────────────────────────────────────
#
# Metric:    cosine  (hnsw:space=cosine in ChromaDB)
# distance:  0 = identical,  1 = orthogonal,  2 = opposite
# score:     1 - distance  (cosine similarity for distances in [0, 1])
# threshold: MAX_COSINE_DISTANCE = 0.35 — initial value, not yet calibrated
#
# EMBEDDING NORMALISATION:
#   INDEX: SentenceTransformer.encode(...) — normalize_embeddings not set
#   QUERY: SentenceTransformer.encode(...) — normalize_embeddings not set
#   ChromaDB cosine distance computes cosine internally from raw vectors,
#   so explicit normalisation is not required for correct ranking.
#   Scores (1 - distance) are cosine-based but NOT strictly bounded to [0,1]
#   when embeddings are not unit-normalised; in practice ST output is near-unit.
#
MAX_COSINE_DISTANCE = 0.35  # initial baseline threshold; not yet calibrated

# ─── Lazy-loaded globals ──────────────────────────────────────────────────────

_VECTORSTORE = None
_EMBEDDER    = None
_FALLBACK_CHUNKS = None   # cached after first fallback load


def _get_embedder():
    global _EMBEDDER
    if _EMBEDDER is None:
        from sentence_transformers import SentenceTransformer  # lazy import
        _EMBEDDER = SentenceTransformer("all-MiniLM-L6-v2")
    return _EMBEDDER


def _get_vectorstore():
    global _VECTORSTORE
    if _VECTORSTORE is None:
        from .statutes import load_vectorstore
        _VECTORSTORE = load_vectorstore()
    return _VECTORSTORE


def _load_fallback_chunks_from_source() -> list:
    """Expensive: parse all PDFs.  Called once, then cached."""
    from .statutes import load_chunks
    return load_chunks()


def _get_fallback_chunks() -> list:
    """Return cached chunks, parsing the corpus only on first call."""
    global _FALLBACK_CHUNKS
    if _FALLBACK_CHUNKS is None:
        _FALLBACK_CHUNKS = _load_fallback_chunks_from_source()
    return _FALLBACK_CHUNKS


# ─── Main Retrieval Function ──────────────────────────────────────────────────


def retrieve_statutes(question: str, top_k: int = 10) -> pd.DataFrame:
    """
    Semantic retrieval from vectorstore using question embedding.

    Falls back to keyword search if vectorstore is unavailable or
    no chunk passes the cosine-distance threshold.

    Returns a DataFrame with columns:
        code, section, title, text, source, score
    score = cosine similarity (0..1; higher is more relevant).
    """
    try:
        vectorstore = _get_vectorstore()
        embedder    = _get_embedder()
    except Exception:
        return fallback_keyword_search(question, top_k)

    query_vec = embedder.encode([question], convert_to_numpy=True)[0]

    try:
        results = vectorstore.query(
            query_embeddings=[query_vec],
            n_results=top_k,
            include=["metadatas", "documents", "distances"],
        )
    except Exception:
        return fallback_keyword_search(question, top_k)

    if not results or not results.get("documents") or not results["documents"][0]:
        return fallback_keyword_search(question, top_k)

    rows = []
    try:
        for doc, meta, dist in zip(
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0],
        ):
            if dist <= MAX_COSINE_DISTANCE:
                rows.append({
                    "code":    meta.get("code", ""),
                    "section": meta.get("section", ""),
                    "title":   meta.get("title", ""),
                    "text":    doc,
                    "source":  "semantic",
                    # cosine similarity: 0 (irrelevant) … 1 (identical)
                    "score":   round(1.0 - dist, 4),
                })
    except Exception:
        return fallback_keyword_search(question, top_k)

    if rows:
        return pd.DataFrame(rows).sort_values("score", ascending=False)

    return fallback_keyword_search(question, top_k)


def fallback_keyword_search(keyword: str, top_k: int = 10) -> pd.DataFrame:
    """
    Literal keyword fallback — scans cached parsed chunks for the keyword.

    PDF parsing is performed once on the first call; subsequent fallback
    queries search the cached parsed chunks without re-reading the source
    documents.  Each query still performs a linear scan of all cached chunks
    (O(n) in number of chunks ≈ 69 k), so this is NOT an O(1) operation
    per query — only the expensive PDF I/O is amortised.
    """
    keyword_lower = keyword.lower()
    fallback_hits = []

    try:
        all_chunks = _get_fallback_chunks()
    except Exception:
        return pd.DataFrame()

    for chunk in all_chunks:
        if (keyword_lower in chunk.get("text", "").lower()
                or keyword_lower in chunk.get("title", "").lower()):
            fallback_hits.append({
                "code":    chunk["code"],
                "section": chunk["section"],
                "title":   chunk["title"],
                "text":    chunk["text"],
                "source":  "keyword",
                "score":   None,
            })

    fallback_hits.sort(key=lambda x: len(x["text"]))
    return pd.DataFrame(fallback_hits[:top_k])


# ─── Intent Router ────────────────────────────────────────────────────────────


def answer(question: str) -> pd.DataFrame:
    """
    Main entry-point: classify intent and route to the appropriate query.
    """
    try:
        intent, topic = parse_intent(question)
    except Exception:
        return retrieve_statutes(question)

    intent_query_map = {
        "punishment":    f"punishment for {topic}",
        "definition":    f"definition of {topic}",
        "offence_scope": f"elements of offence {topic}",
        "penalty_min":   f"minimum penalty for {topic}",
        "penalty_max":   f"maximum penalty for {topic}",
        "penalty_range": f"penalty range for {topic}",
        "statute_text":  f"statute text {topic}",
        "procedure":     f"procedure {topic}",
        "bail":          f"bail conditions {topic}",
    }

    query = intent_query_map.get(intent, question)
    return retrieve_statutes(query)
