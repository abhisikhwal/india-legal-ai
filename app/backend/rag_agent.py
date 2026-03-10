# app/backend/rag_agent.py

import pandas as pd
from pathlib import Path
from sentence_transformers import SentenceTransformer
from .intents import parse_intent

# ─── Lazy-loaded globals (avoid crash on import when vectorstore not built) ──

_VECTORSTORE = None
_EMBEDDER = None

def _get_embedder():
    global _EMBEDDER
    if _EMBEDDER is None:
        _EMBEDDER = SentenceTransformer("all-MiniLM-L6-v2")
    return _EMBEDDER

def _get_vectorstore():
    global _VECTORSTORE
    if _VECTORSTORE is None:
        from .statutes import load_vectorstore
        _VECTORSTORE = load_vectorstore()
    return _VECTORSTORE

# ─── Main Retrieval Function ────────────────────────────────────────────────

def retrieve_statutes(question: str, top_k: int = 10) -> pd.DataFrame:
    """
    Semantic retrieval from vectorstore using question embedding.
    Falls back to keyword search if vectorstore unavailable or match is weak.
    """
    try:
        vectorstore = _get_vectorstore()
        embedder = _get_embedder()
    except Exception:
        return fallback_keyword_search(question, top_k)

    query_vec = embedder.encode([question], convert_to_numpy=True)[0]
    try:
        results = vectorstore.query(
            query_embeddings=[query_vec],
            n_results=top_k,
            include=["metadatas", "documents", "distances"]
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
            results["distances"][0]
        ):
            if dist <= 0.7:
                rows.append({
                    "code": meta.get("code", ""),
                    "section": meta.get("section", ""),
                    "title": meta.get("title", ""),
                    "text": doc,
                    "source": "semantic",
                    "score": round(1 - dist, 4),  # convert distance → similarity
                })
    except Exception:
        return fallback_keyword_search(question, top_k)

    if rows:
        return pd.DataFrame(rows).sort_values("score", ascending=False)

    return fallback_keyword_search(question, top_k)


def fallback_keyword_search(keyword: str, top_k: int = 10) -> pd.DataFrame:
    """
    Keyword fallback: scans all chunks for literal matches.
    Used when vectorstore is unavailable or semantic match is weak.
    """
    fallback_hits = []
    keyword_lower = keyword.lower()

    try:
        from .statutes import load_chunks
        all_chunks = load_chunks()
    except Exception:
        return pd.DataFrame()

    for chunk in all_chunks:
        if keyword_lower in chunk["text"].lower() or keyword_lower in chunk["title"].lower():
            fallback_hits.append({
                "code": chunk["code"],
                "section": chunk["section"],
                "title": chunk["title"],
                "text": chunk["text"],
                "source": "keyword",
                "score": None,
            })

    fallback_hits.sort(key=lambda x: len(x["text"]))
    return pd.DataFrame(fallback_hits[:top_k])


# ─── Intent Router ───────────────────────────────────────────────────────────

def answer(question: str) -> pd.DataFrame:
    """
    Main entrypoint: classify intent and route to the appropriate retrieval query.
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
    }

    query = intent_query_map.get(intent, question)
    return retrieve_statutes(query)
