"""
ChromaDB vector-store build and load utilities.

Canonical implementation; app/backend/statutes.py delegates here.
Heavy imports (chromadb, sentence_transformers, tqdm) are lazy.
"""
from pathlib import Path
from typing import List, Dict

from legal_ai.config import (
    CORPUS_DIR,
    VECTOR_DIR,
    COLLECTION_NAME,
    EMBEDDING_MODEL,
)
from legal_ai.ingestion.chunker import chunk_pdf

# ─── Backward-compatible path aliases (some code imports these directly) ──────
RAW_DIR = CORPUS_DIR


# ─── Lazy embedder ────────────────────────────────────────────────────────────

_EMBEDDER = None


def _get_embedder():
    global _EMBEDDER
    if _EMBEDDER is None:
        from sentence_transformers import SentenceTransformer  # lazy
        _EMBEDDER = SentenceTransformer(EMBEDDING_MODEL)
    return _EMBEDDER


# ─── Build Vectorstore ────────────────────────────────────────────────────────

def build_vectorstore(
    corpus_dir: Path = CORPUS_DIR,
    vector_dir: Path = VECTOR_DIR,
    collection: str  = COLLECTION_NAME,
) -> None:
    """
    Parse all PDFs in corpus_dir, embed them, and persist to ChromaDB.

    Distance metric: cosine  (hnsw:space=cosine)
    Score formula:   score = 1 - distance  (higher = more similar)
    Threshold used in retrieval: distance <= MAX_COSINE_DISTANCE (= 0.35)

    Lazy-imports fitz, chromadb, tqdm, and sentence_transformers.
    """
    import chromadb  # lazy
    from tqdm import tqdm  # lazy

    print(f"[INFO] Loading PDFs from: {corpus_dir}")
    pdf_files  = sorted(corpus_dir.glob("*.pdf"))
    all_chunks: List[Dict] = []

    for pdf in tqdm(pdf_files, desc="Chunking PDFs"):
        all_chunks.extend(chunk_pdf(pdf))

    print(f"[OK] Total chunks extracted: {len(all_chunks)}")

    vector_dir.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(vector_dir))

    try:
        client.delete_collection(collection)
    except Exception:
        pass

    statutes = client.create_collection(
        name=collection,
        metadata={"hnsw:space": "cosine"},   # MUST be cosine — matches retrieval threshold
    )

    embedder = _get_embedder()
    print("[INFO] Embedding and inserting into vectorstore…")
    for i in tqdm(range(0, len(all_chunks), 32), desc="Inserting chunks"):
        batch      = all_chunks[i : i + 32]
        texts      = [c["text"] for c in batch]
        embeddings = embedder.encode(texts, convert_to_numpy=True)
        metadatas  = [
            {"code": c["code"], "section": c["section"],
             "title": c["title"], "type": c["type"]}
            for c in batch
        ]
        ids = [c["id"] for c in batch]
        statutes.add(documents=texts, embeddings=embeddings,
                     metadatas=metadatas, ids=ids)

    print(f"[OK] ChromaDB vectorstore built at: {vector_dir}")
    print(f"   Metric : cosine  (hnsw:space=cosine)")
    print(f"   Chunks : {len(all_chunks)}")


# ─── Load Vectorstore ─────────────────────────────────────────────────────────

def load_vectorstore(
    vector_dir: Path = VECTOR_DIR,
    collection: str  = COLLECTION_NAME,
):
    """Load the existing ChromaDB collection.  Raises if not built yet."""
    import chromadb  # lazy
    client = chromadb.PersistentClient(path=str(vector_dir))
    return client.get_collection(collection)


# ─── Load Raw Chunks (for cached fallback search) ─────────────────────────────

def load_chunks(corpus_dir: Path = CORPUS_DIR) -> List[Dict]:
    """
    Re-parse all PDFs and return a flat list of chunks.

    EXPENSIVE — only called once via the retrieval engine's fallback cache.
    Subsequent fallback queries reuse the in-process cache.
    """
    chunks: List[Dict] = []
    for pdf in sorted(corpus_dir.glob("*.pdf")):
        chunks.extend(chunk_pdf(pdf))
    return chunks
