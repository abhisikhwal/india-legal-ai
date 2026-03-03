# app/backend/rag_agent.py

import pandas as pd
from pathlib import Path
from sentence_transformers import SentenceTransformer

from .statutes import load_vectorstore
from .intents import parse_intent

# ─── Load the Vectorstore ───────────────────────────────────────────────────
VECTORSTORE = load_vectorstore()
EMBEDDER = SentenceTransformer("all-MiniLM-L6-v2")

# ─── Main Retrieval Function ────────────────────────────────────────────────

def retrieve_statutes(question: str, top_k: int = 10) -> pd.DataFrame:
    """
    Semantic retrieval from vectorstore using question embedding.
    Falls back to keyword search if semantic matches weak.
    """

    query_vec = EMBEDDER.encode([question], convert_to_numpy=True)[0]
    results = VECTORSTORE.query(
        query_embeddings=[query_vec],
        n_results=top_k,
        include=["metadatas", "documents"]
    )

    # 🔥 If results are None or empty, fallback immediately
    if not results or not results.get("documents") or not results["documents"][0]:
        return fallback_keyword_search(question, top_k)

    rows = []
    try:
        for doc, meta, dist in zip(results["documents"][0], results["metadatas"][0], results["distances"][0]):
            if dist <= 0.7:  # strict semantic match only
                rows.append({
                    "code": meta.get("code", ""),
                    "section": meta.get("section", ""),
                    "title": meta.get("title", ""),
                    "text": doc,
                    "source": "semantic",
                    "score": dist
                })
    except Exception:
        # If anything weird happens (e.g., results are None), fallback
        return fallback_keyword_search(question, top_k)

    if rows:
        return pd.DataFrame(rows)

    # If strict semantic rows are empty, fallback manually
    return fallback_keyword_search(question, top_k)

# ─── Fallback function already present ───
def fallback_keyword_search(keyword: str, top_k: int = 10) -> pd.DataFrame:
    """
    Simple fallback: Scan all chunks and find keyword matches.
    """
    fallback_hits = []
    keyword_lower = keyword.lower()

    # Reload chunks manually
    from .statutes import load_chunks
    all_chunks = load_chunks()

    for chunk in all_chunks:
        if keyword_lower in chunk["text"].lower() or keyword_lower in chunk["title"].lower():
            fallback_hits.append({
                "code": chunk["code"],
                "section": chunk["section"],
                "title": chunk["title"],
                "text": chunk["text"],
                "source": "fallback",
                "score": None,  # fallback hits won't have a semantic score
            })

    fallback_hits.sort(key=lambda x: len(x["text"]))
    return pd.DataFrame(fallback_hits[:top_k])



# ─── Intent Router (Future fine-grained handlers can be added) ───────────────

def answer(question: str) -> pd.DataFrame:
    """
    Main entrypoint: decides how to handle the question.
    """
    try:
        intent, topic = parse_intent(question)
    except Exception:
        # If no intent detected, fallback to full statute RAG
        return retrieve_statutes(question)

    if intent == "punishment":
        # You can later create retrieve_punishment(topic)
        return retrieve_statutes(f"punishment for {topic}")

    if intent == "definition":
        # Later: definition-specific retrieval
        return retrieve_statutes(f"definition of {topic}")

    if intent == "offence_scope":
        return retrieve_statutes(f"elements of offence {topic}")

    if intent == "penalty_min":
        return retrieve_statutes(f"minimum penalty for {topic}")

    if intent == "penalty_max":
        return retrieve_statutes(f"maximum penalty for {topic}")

    if intent == "penalty_range":
        return retrieve_statutes(f"penalty range for {topic}")

    if intent == "statute_text":
        return retrieve_statutes(f"statute text {topic}")

    # fallback if nothing matches
    return retrieve_statutes(question)
