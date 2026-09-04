# app/backend/statutes.py
"""
PDF chunking and ChromaDB vector-store management.

Phase 2A changes:
- EMBEDDER is now lazy-loaded (was module-level, causing crash on import)
- Collections are created with hnsw:space=cosine (was default L2)
  → If you have an existing vectorstore built with L2, rebuild it.
"""

import re
from pathlib import Path
from typing import List, Dict
import uuid

# ─── Paths ───────────────────────────────────────────────────────────────────

RAW_DIR    = Path(__file__).resolve().parents[2] / "data" / "raw" / "central"
VECTOR_DIR = Path(__file__).resolve().parents[2] / "data" / "vectorstore" / "central"

# ─── Lazy embedder (was module-level — caused crash on every import) ──────────

_EMBEDDER = None


def _get_embedder():
    global _EMBEDDER
    if _EMBEDDER is None:
        from sentence_transformers import SentenceTransformer  # lazy import
        _EMBEDDER = SentenceTransformer("all-MiniLM-L6-v2")
    return _EMBEDDER


# ─── Regular Expressions ─────────────────────────────────────────────────────

SECTION_RE = re.compile(r'^\s*(Section\s+)?(\d+[A-Za-z\-]*)[\.:]?\s*(.*)', re.I)

# ─── Helper Functions ─────────────────────────────────────────────────────────


def detect_doc_type(pdf_path: Path) -> str:
    name = pdf_path.stem.lower()
    if "notification" in name:
        return "notification"
    if "rules" in name:
        return "rule"
    if "circular" in name or "order" in name:
        return "circular"
    return "act"


def clean_text(text: str) -> str:
    return re.sub(r'\s+', ' ', text).strip()


def clean_title(raw_title: str, text: str) -> str:
    """Return the best available title, falling back to the first line of text."""
    raw_title = (raw_title or "").strip()
    if raw_title and len(raw_title) > 5:
        return raw_title
    first_line = text.strip().split("\n")[0]
    if len(first_line) > 5:
        return first_line.strip()
    return text.strip()[:50]


# ─── Chunking PDFs ────────────────────────────────────────────────────────────


def chunk_pdf(pdf_path: Path) -> List[Dict]:
    import fitz  # lazy import (PyMuPDF)
    doc = fitz.open(pdf_path)
    act_code = pdf_path.stem.lower()
    doc_type = detect_doc_type(pdf_path)

    chunks: List[Dict] = []

    if doc_type == "act":
        current_section = None
        current_title   = ""
        current_text    = ""

        for page in doc:
            text = page.get_text()
            lines = text.splitlines()
            for line in lines:
                match = SECTION_RE.match(line)
                if match:
                    if current_section:
                        chunks.append({
                            "id":      str(uuid.uuid4()),
                            "code":    act_code,
                            "section": current_section,
                            "title":   clean_title(current_title, current_text),
                            "text":    clean_text(current_text),
                            "type":    "act",
                        })
                    current_section = match.group(2)
                    current_title   = match.group(3)
                    current_text    = ""
                else:
                    if current_section:
                        current_text += " " + line.strip()

        if current_section:
            chunks.append({
                "id":      str(uuid.uuid4()),
                "code":    act_code,
                "section": current_section,
                "title":   clean_title(current_title, current_text),
                "text":    clean_text(current_text),
                "type":    "act",
            })

    else:
        # Rules, Notifications, Circulars → page-wise chunks
        for i, page in enumerate(doc):
            text = page.get_text()
            if clean_text(text):
                chunks.append({
                    "id":      str(uuid.uuid4()),
                    "code":    act_code,
                    "section": f"page_{i + 1}",
                    "title":   clean_title("", text),
                    "text":    clean_text(text),
                    "type":    doc_type,
                })

    return chunks


# ─── Build Vectorstore ────────────────────────────────────────────────────────


def build_vectorstore():
    """
    Parse all PDFs in RAW_DIR, embed them, and persist to ChromaDB.
    Lazy-imports fitz, chromadb, tqdm, and sentence_transformers.

    Distance metric: cosine  (hnsw:space=cosine)
    Similarity = 1 - distance  (range 0..1 for non-negative cosine similarity)
    Threshold used in retrieval: distance <= 0.35  (~cosine_similarity >= 0.65)

    NOTE: If a vectorstore already exists from a previous L2 build, delete
    data/vectorstore/central/ before rebuilding.
    """
    import chromadb  # lazy import
    from tqdm import tqdm  # lazy import
    print("[INFO] Loading PDFs from:", RAW_DIR)
    pdf_files  = sorted(RAW_DIR.glob("*.pdf"))
    all_chunks: List[Dict] = []

    for pdf in tqdm(pdf_files, desc="Chunking PDFs"):
        chunks = chunk_pdf(pdf)
        all_chunks.extend(chunks)

    print(f"[OK] Total chunks extracted: {len(all_chunks)}")

    VECTOR_DIR.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(VECTOR_DIR))

    try:
        client.delete_collection("statutes")
    except Exception:
        pass

    # ── cosine distance (Phase 2A fix) ───────────────────────────────────────
    statutes = client.create_collection(
        name="statutes",
        metadata={"hnsw:space": "cosine"},
    )

    embedder = _get_embedder()
    print("[INFO] Embedding and inserting into vectorstore...")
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

    print(f"[OK] ChromaDB vectorstore built at: {VECTOR_DIR}")
    print(f"   Metric : cosine  (hnsw:space=cosine)")
    print(f"   Chunks : {len(all_chunks)}")


# ─── Load Vectorstore ─────────────────────────────────────────────────────────


def load_vectorstore():
    """Load the existing ChromaDB collection.  Raises if not built yet."""
    import chromadb  # lazy import
    client   = chromadb.PersistentClient(path=str(VECTOR_DIR))
    statutes = client.get_collection("statutes")
    return statutes


# ─── Load Raw Chunks (for fallback keyword search) ────────────────────────────


def load_chunks() -> List[Dict]:
    """
    Re-parse all PDFs and return a flat list of chunks.

    This is EXPENSIVE — only called once via rag_agent._get_fallback_chunks()
    and then cached in-process.
    """
    chunks: List[Dict] = []
    for pdf in sorted(RAW_DIR.glob("*.pdf")):
        chunks.extend(chunk_pdf(pdf))
    return chunks
