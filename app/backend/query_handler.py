# app/backend/query_handler.py

import json
import os
from pathlib import Path
from sentence_transformers import SentenceTransformer

# ─── Lazy-loaded globals ──────────────────────────────────────────────────────

_collection = None
_embedder = None
_ollama_client = None
_summary_lookup = None

VECTOR_DIR  = Path(__file__).resolve().parents[2] / "data" / "vectorstore" / "central"
SUMMARY_FILE = Path(__file__).resolve().parents[2] / "data" / "processed" / "central" / "summaries.jsonl"


def _get_collection():
    global _collection
    if _collection is None:
        from chromadb import PersistentClient
        client = PersistentClient(path=str(VECTOR_DIR))
        _collection = client.get_collection("statutes")
    return _collection


def _get_embedder():
    global _embedder
    if _embedder is None:
        _embedder = SentenceTransformer("all-MiniLM-L6-v2")
    return _embedder


def _get_ollama():
    global _ollama_client
    if _ollama_client is None:
        from ollama import Client
        _ollama_client = Client(host=os.getenv("OLLAMA_HOST", "http://localhost:11434"))
    return _ollama_client


def _get_summary_lookup() -> dict:
    global _summary_lookup
    if _summary_lookup is None:
        _summary_lookup = {}
        if SUMMARY_FILE.exists():
            with open(SUMMARY_FILE, "r", encoding="utf-8") as f:
                for line in f:
                    record = json.loads(line)
                    _summary_lookup[record["id"]] = record
    return _summary_lookup


# ─── Main Query Function ──────────────────────────────────────────────────────

def ask_with_context(query: str, k: int = 8, use_summaries: bool = True) -> str:
    """
    Retrieve top-k statute chunks relevant to the query, then generate
    a grounded answer using a local LLM (Ollama/Mistral).

    Args:
        query: Natural language legal question.
        k: Number of chunks to retrieve.
        use_summaries: If True, substitute pre-computed summaries where available.

    Returns:
        LLM-generated answer string.
    """
    collection     = _get_collection()
    embedder       = _get_embedder()
    ollama_client  = _get_ollama()
    summary_lookup = _get_summary_lookup()

    query_embedding = embedder.encode([query], convert_to_numpy=True)[0]

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=k,
        include=["documents", "metadatas", "ids"]
    )

    context_blocks = []
    for doc, meta, doc_id in zip(
        results["documents"][0],
        results["metadatas"][0],
        results["ids"][0]
    ):
        text = summary_lookup[doc_id]["summary"] if (use_summaries and doc_id in summary_lookup) else doc
        source = f"{meta.get('code', '?').upper()} — Sec. {meta.get('section', '?')}"
        context_blocks.append(f"[{source}]\n{text}")

    prompt = (
        "You are a precise legal assistant for Indian law. "
        "Answer the question using only the legal context below. "
        "Cite the act and section number in your answer.\n\n"
        "Legal Context:\n"
        + "\n\n".join(context_blocks)
        + f"\n\nQuestion: {query}\n\nAnswer:"
    )

    response = ollama_client.chat(
        model=os.getenv("OLLAMA_MODEL", "mistral"),
        messages=[{"role": "user", "content": prompt}]
    )
    return response["message"]["content"]
