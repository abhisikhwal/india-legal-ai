# app/backend/statutes.py

import re
from pathlib import Path
from typing import List, Dict
import fitz  # PyMuPDF
from tqdm import tqdm
import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer
import uuid

# ─── Globals ────────────────────────────────────────────────────────────────

RAW_DIR = Path(__file__).resolve().parents[2] / "data" / "raw" / "central"
VECTOR_DIR = Path(__file__).resolve().parents[2] / "data" / "vectorstore" / "central"

EMBEDDER = SentenceTransformer("all-MiniLM-L6-v2")

# ─── Regular Expressions ─────────────────────────────────────────────────────

SECTION_RE = re.compile(r'^\s*(Section\s+)?(\d+[A-Za-z\-]*)[\.:]?\s*(.*)', re.I)

# ─── Helper Functions ────────────────────────────────────────────────────────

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
    """
    Improve missing or weak titles.
    """
    raw_title = (raw_title or "").strip()

    if raw_title and len(raw_title) > 5:
        return raw_title

    # fallback: first non-empty line from text
    first_line = text.strip().split("\n")[0]
    if len(first_line) > 5:
        return first_line.strip()

    return text.strip()[:50]

# ─── Chunking PDFs ───────────────────────────────────────────────────────────

def chunk_pdf(pdf_path: Path) -> List[Dict]:
    doc = fitz.open(pdf_path)
    act_code = pdf_path.stem.lower()
    doc_type = detect_doc_type(pdf_path)

    chunks = []

    if doc_type == "act":
        current_section = None
        current_title = ""
        current_text = ""

        for page in doc:
            text = page.get_text()
            lines = text.splitlines()
            for line in lines:
                match = SECTION_RE.match(line)
                if match:
                    if current_section:
                        chunks.append({
                            "id": str(uuid.uuid4()),
                            "code": act_code,
                            "section": current_section,
                            "title": clean_title(current_title, current_text),
                            "text": clean_text(current_text),
                            "type": "act"
                        })
                    current_section = match.group(2)
                    current_title = match.group(3)
                    current_text = ""
                else:
                    if current_section:
                        current_text += " " + line.strip()

        if current_section:
            chunks.append({
                "id": str(uuid.uuid4()),
                "code": act_code,
                "section": current_section,
                "title": clean_title(current_title, current_text),
                "text": clean_text(current_text),
                "type": "act"
            })

    else:
        # Rules, Notifications, Circulars -> pagewise chunks
        for i, page in enumerate(doc):
            text = page.get_text()
            if clean_text(text):
                chunks.append({
                    "id": str(uuid.uuid4()),
                    "code": act_code,
                    "section": f"page_{i+1}",
                    "title": clean_title("", text),
                    "text": clean_text(text),
                    "type": doc_type
                })

    return chunks

# ─── Build Vectorstore ───────────────────────────────────────────────────────

def build_vectorstore():
    print("🔵 Loading PDFs from:", RAW_DIR)
    pdf_files = sorted(RAW_DIR.glob("*.pdf"))
    all_chunks = []

    for pdf in tqdm(pdf_files, desc="Chunking PDFs"):
        chunks = chunk_pdf(pdf)
        all_chunks.extend(chunks)
    
    print(f"✅ Total chunks extracted: {len(all_chunks)}")

    VECTOR_DIR.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(VECTOR_DIR))

    try:
        client.delete_collection("statutes")
    except:
        pass

    statutes = client.create_collection(name="statutes")

    print("🟣 Embedding and inserting into vectorstore...")
    for i in tqdm(range(0, len(all_chunks), 32), desc="Inserting chunks"):
        batch = all_chunks[i:i+32]
        texts = [c["text"] for c in batch]
        embeddings = EMBEDDER.encode(texts, convert_to_numpy=True)
        metadatas = [{"code": c["code"], "section": c["section"], "title": c["title"], "type": c["type"]} for c in batch]
        ids = [c["id"] for c in batch]
        statutes.add(documents=texts, embeddings=embeddings, metadatas=metadatas, ids=ids)

    print("✅ ChromaDB vectorstore built at:", VECTOR_DIR)

# ─── Load Vectorstore ────────────────────────────────────────────────────────

def load_vectorstore():
    client = chromadb.PersistentClient(path=str(VECTOR_DIR))
    statutes = client.get_collection("statutes")
    return statutes

# ─── Load Raw Chunks ──────────────────────────────────────────────────────────

def load_chunks() -> List[Dict]:
    """
    Load all chunks manually from PDFs without embeddings.
    Useful for fallback keyword search.
    """
    chunks = []
    pdf_files = sorted(RAW_DIR.glob("*.pdf"))

    for pdf in pdf_files:
        chunks.extend(chunk_pdf(pdf))

    return chunks
