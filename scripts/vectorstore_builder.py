import json
from pathlib import Path
from tqdm import tqdm
import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer

# ─── Config Paths ─────────────────────────────────────────────────────────────

CHUNKS_FILE = Path("data/processed/central/extracted_chunks.jsonl")  # Change path if needed
VECTOR_DIR = Path("data/vectorstore/central")
VECTOR_DIR.mkdir(parents=True, exist_ok=True)

# ─── Load Extracted Chunks ────────────────────────────────────────────────────

print(f"📦 Loading extracted chunks from {CHUNKS_FILE}")
with open(CHUNKS_FILE, "r", encoding="utf-8") as f:
    chunks = []
    for line in f:
        line = line.strip()
        if not line:
            continue
        obj = json.loads(line)
        if "metadata" in obj:
            chunks.append(obj)

print(f"✅ Loaded {len(chunks)} valid chunks with metadata.")

# ─── Initialize ChromaDB ──────────────────────────────────────────────────────

client = chromadb.PersistentClient(path=str(VECTOR_DIR))

try:
    client.delete_collection("statutes")
except Exception:
    pass

collection = client.create_collection(name="statutes")

# ─── Embedding Model ──────────────────────────────────────────────────────────

EMBEDDER = SentenceTransformer("all-MiniLM-L6-v2")

# ─── Insertion Loop ───────────────────────────────────────────────────────────

print("🟣 Embedding and inserting chunks into vectorstore...")
batch_size = 32
for b in tqdm(range(0, len(chunks), batch_size), desc="Inserting batches"):
    batch = chunks[b:b+batch_size]
    texts = [c["text"] for c in batch]
    def sanitize_metadata(md):
        return {
            k: (v if v is not None else "Unknown")
            for k, v in md.items()
        }

    metadatas = [sanitize_metadata(c["metadata"]) for c in batch]
    ids = [f"{b+i}" for i in range(len(batch))]

    embeddings = EMBEDDER.encode(texts, convert_to_numpy=True)
    collection.add(
        documents=texts,
        embeddings=embeddings,
        metadatas=metadatas,
        ids=ids
    )

print(f"✅ Vectorstore built with {len(chunks)} entries at {VECTOR_DIR}")
