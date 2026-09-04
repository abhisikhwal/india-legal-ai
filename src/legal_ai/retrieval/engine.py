"""
Canonical retrieval engine for India Legal AI.

Phase 5: hybrid Reciprocal Rank Fusion (dense + BM25) is the default
production path after DEV bake-off selection. Dense-only and BM25-only
remain available for diagnostics and experiments.

Phase 2A / 2B notes retained for dense path:
- Distance metric: cosine  (hnsw:space=cosine in ChromaDB)
- MAX_COSINE_DISTANCE = 0.35: initial uncalibrated threshold — not optimal.
- Score formula (dense): score = 1 - distance
"""

import pandas as pd

from legal_ai.config import MAX_COSINE_DISTANCE, DEFAULT_TOP_K
from legal_ai.intents.classifier import parse_intent

# ─── Lazy-loaded globals ──────────────────────────────────────────────────────

_VECTORSTORE     = None
_EMBEDDER        = None
_FALLBACK_CHUNKS = None   # cached after first fallback load
_USE_HYBRID      = True   # Phase 5 canonical default


def _get_embedder():
    global _EMBEDDER
    if _EMBEDDER is None:
        from sentence_transformers import SentenceTransformer  # lazy
        from legal_ai.config import EMBEDDING_MODEL
        _EMBEDDER = SentenceTransformer(EMBEDDING_MODEL)
    return _EMBEDDER


def _get_vectorstore():
    global _VECTORSTORE
    if _VECTORSTORE is None:
        from legal_ai.ingestion.indexer import load_vectorstore
        _VECTORSTORE = load_vectorstore()
    return _VECTORSTORE


def _load_fallback_chunks_from_source() -> list:
    """Expensive: parse all PDFs.  Called once, then cached."""
    from legal_ai.ingestion.indexer import load_chunks
    return load_chunks()


def _get_fallback_chunks() -> list:
    """Return cached chunks, parsing the corpus only on first call."""
    global _FALLBACK_CHUNKS
    if _FALLBACK_CHUNKS is None:
        _FALLBACK_CHUNKS = _load_fallback_chunks_from_source()
    return _FALLBACK_CHUNKS


def _hits_to_dataframe(hits: list[dict]) -> pd.DataFrame:
    if not hits:
        return pd.DataFrame(
            columns=[
                "code", "section", "title", "text", "source", "score",
                "chunk_id", "dense_rank", "dense_score", "bm25_rank",
                "bm25_score", "rrf_score", "final_rank",
            ]
        )
    rows = []
    for h in hits:
        rows.append({
            "code": h.get("code", ""),
            "section": h.get("section", ""),
            "title": h.get("title", ""),
            "text": h.get("text", ""),
            "source": h.get("source", ""),
            "score": h.get("score"),
            "chunk_id": h.get("chunk_id", ""),
            "dense_rank": h.get("dense_rank"),
            "dense_score": h.get("dense_score"),
            "bm25_rank": h.get("bm25_rank"),
            "bm25_score": h.get("bm25_score"),
            "rrf_score": h.get("rrf_score"),
            "final_rank": h.get("final_rank"),
        })
    return pd.DataFrame(rows)


# ─── Main Retrieval Function ──────────────────────────────────────────────────

def retrieve_statutes(question: str, top_k: int = DEFAULT_TOP_K) -> pd.DataFrame:
    """
    Canonical retrieval entry point.

    Phase 5 default: Hybrid RRF (dense + BM25) with frozen DEV-selected
    parameters (rrf_k=40, depths=50). Falls back to dense-only, then keyword,
    if hybrid components are unavailable.
    """
    if _USE_HYBRID:
        try:
            from legal_ai.retrieval.hybrid import retrieve_hybrid
            hits = retrieve_hybrid(
                question,
                top_k=top_k,
                rrf_k=40,
                dense_depth=50,
                bm25_depth=50,
                dense_weight=1.0,
                bm25_weight=1.0,
                bm25_k1=1.5,
                bm25_b=0.75,
            )
            if hits:
                return _hits_to_dataframe(hits)
        except Exception:
            pass

    # Dense-only fallback (legacy path)
    try:
        from legal_ai.retrieval.dense import retrieve_dense
        hits = retrieve_dense(question, top_k=top_k, apply_threshold=True)
        if hits:
            return _hits_to_dataframe(hits)
    except Exception:
        pass

    return fallback_keyword_search(question, top_k)


def fallback_keyword_search(keyword: str, top_k: int = DEFAULT_TOP_K) -> pd.DataFrame:
    """
    Literal keyword fallback — scans cached parsed chunks for the keyword.

    PDF parsing is performed once on the first call; subsequent fallback
    queries search the cached parsed chunks without re-reading the source
    documents.  Not BM25 — linear substring scan only.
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
                "chunk_id": chunk.get("id", ""),
                "dense_rank": None,
                "dense_score": None,
                "bm25_rank": None,
                "bm25_score": None,
                "rrf_score": None,
                "final_rank": None,
            })

    fallback_hits.sort(key=lambda x: len(x["text"]))
    return pd.DataFrame(fallback_hits[:top_k])


# ─── Intent Router ────────────────────────────────────────────────────────────

def answer(question: str) -> pd.DataFrame:
    """
    Main entry-point: classify intent and route to the appropriate query.
    Returns a DataFrame of retrieved statute sections.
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
