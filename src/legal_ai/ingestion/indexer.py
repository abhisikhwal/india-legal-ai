"""
ChromaDB vector-store build and load utilities.

Canonical implementation; app/backend/statutes.py delegates here.
Heavy imports (chromadb, sentence_transformers, tqdm) are lazy.

Phase 4A: build_vectorstore() now skips chunks with empty text before
embedding, so the vectorstore contains only retrievable content.
Empty-text chunks (genuinely omitted or very short sections) are logged
but not indexed.  The corpus build fingerprint is written to
data/corpus_fingerprint.json after each successful build.
"""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Dict

from legal_ai.config import (
    CORPUS_DIR,
    VECTOR_DIR,
    COLLECTION_NAME,
    EMBEDDING_MODEL,
)
from legal_ai.ingestion.chunker import chunk_pdf, CHUNKER_VERSION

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

    Phase 4A: chunks with empty text are skipped before embedding.  They are
    counted and reported but not indexed — an empty string cannot represent
    a retrievable statutory provision.

    A corpus build fingerprint is written to data/corpus_fingerprint.json.

    Lazy-imports fitz, chromadb, tqdm, and sentence_transformers.
    """
    import chromadb  # lazy
    from tqdm import tqdm  # lazy

    print(f"[INFO] Loading PDFs from: {corpus_dir}")
    pdf_files  = sorted(corpus_dir.glob("*.pdf"))
    all_chunks: List[Dict] = []

    for pdf in tqdm(pdf_files, desc="Chunking PDFs"):
        all_chunks.extend(chunk_pdf(pdf))

    total_chunks    = len(all_chunks)
    indexable       = [c for c in all_chunks if c["text"].strip()]
    empty_chunks    = total_chunks - len(indexable)

    print(f"[OK] Total chunks extracted  : {total_chunks}")
    print(f"     Non-empty (indexable)   : {len(indexable)}")
    print(f"     Empty (skipped)         : {empty_chunks}")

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
    for i in tqdm(range(0, len(indexable), 32), desc="Inserting chunks"):
        batch      = indexable[i : i + 32]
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

    content_sha256 = compute_corpus_content_sha256(all_chunks)

    print(f"[OK] ChromaDB vectorstore built at: {vector_dir}")
    print(f"   Metric  : cosine  (hnsw:space=cosine)")
    print(f"   Vectors : {len(indexable)}")
    print(f"   Content SHA-256: {content_sha256}")

    # ── Write corpus build fingerprint ────────────────────────────────────────
    _write_fingerprint(
        corpus_dir=corpus_dir,
        chunker_version=CHUNKER_VERSION,
        total_chunks=total_chunks,
        non_empty_chunks=len(indexable),
        empty_chunks=empty_chunks,
        pdf_count=len(pdf_files),
        corpus_content_sha256=content_sha256,
    )


# ─── Corpus Build Fingerprint ────────────────────────────────────────────────

def compute_corpus_content_sha256(all_chunks: List[Dict]) -> str:
    """
    Compute a deterministic SHA-256 hash over the canonical corpus content.

    The hash is derived from sorted (act_code, section, text) triples so that:
      * Identical corpus content  => identical hash across separate builds.
      * Changed section text      => different hash (even if chunk ID is same).
      * Changed build_date alone  => SAME hash (timestamp excluded).

    Empty-text chunks are included with their empty text so that adding or
    removing empty chunks changes the fingerprint.

    Returns a 64-character hex digest.
    """
    entries = sorted(
        (c["code"], c["section"], c["text"])
        for c in all_chunks
    )
    h = hashlib.sha256()
    for code, section, text in entries:
        # Canonical serialization: tab-separated, newline-terminated
        h.update(f"{code}\t{section}\t{text}\n".encode("utf-8"))
    return h.hexdigest()


def _write_fingerprint(
    corpus_dir: Path,
    chunker_version: str,
    total_chunks: int,
    non_empty_chunks: int,
    empty_chunks: int,
    pdf_count: int,
    corpus_content_sha256: str,
) -> None:
    """
    Write a JSON fingerprint of the corpus build to data/corpus_fingerprint.json.

    Fields:
      chunker_version       — code version that produced this corpus
      build_date_utc        — when this build ran (metadata only, NOT in content hash)
      source_pdf_count      — number of PDFs processed
      total_chunks          — total section chunks (including empty)
      non_empty_chunks      — chunks with non-empty text (indexed in vectorstore)
      empty_chunks          — chunks with empty text (not indexed)
      manifest_sha256       — SHA-256 of corpus_manifest.csv
      corpus_content_sha256 — deterministic hash of (act_code, section, text) triples;
                              SAME across builds if corpus content is unchanged;
                              DIFFERENT if any section text changes.
      corpus_dir            — path used for this build

    Chunk ID semantics:
      source_chunk_id  — stable location identifier: sha256(act_code::section)[:32]
                         Changes only if the act_code or section number changes.
                         Survives text corrections if the section number is stable.
      source_text_sha256 — identifies the ACTUAL extracted content version.
                           Changes whenever section text changes (corrections,
                           re-extraction, amendment updates).
    """
    # Compute manifest SHA256 for the corpus manifest CSV if it exists
    manifest_path = corpus_dir.parent / "corpus_manifest.csv"
    if not manifest_path.exists():
        manifest_path = corpus_dir.parent.parent / "data" / "corpus_manifest.csv"
    if not manifest_path.exists():
        manifest_path = Path("data") / "corpus_manifest.csv"

    manifest_sha256 = None
    if manifest_path.exists():
        raw = manifest_path.read_bytes()
        manifest_sha256 = hashlib.sha256(raw).hexdigest()

    fingerprint = {
        "chunker_version":        chunker_version,
        "build_date_utc":         datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source_pdf_count":       pdf_count,
        "total_chunks":           total_chunks,
        "non_empty_chunks":       non_empty_chunks,
        "empty_chunks":           empty_chunks,
        "manifest_sha256":        manifest_sha256,
        "corpus_content_sha256":  corpus_content_sha256,
        "corpus_dir":             str(corpus_dir),
    }

    # Write alongside data/README.md for visibility
    # corpus_dir = data/raw/central  →  parent.parent = data/
    fp_path = corpus_dir.parent.parent / "corpus_fingerprint.json"
    fp_path.parent.mkdir(parents=True, exist_ok=True)
    fp_path.write_text(
        json.dumps(fingerprint, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"[OK] Corpus fingerprint written: {fp_path}")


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
