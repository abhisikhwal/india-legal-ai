"""
Central configuration for India Legal AI.

All constants are readable from environment variables so the project
can be tested and run from different locations without code changes.

Environment variables (all optional — defaults shown):
    LEGAL_AI_CORPUS_DIR          data/raw/central
    LEGAL_AI_VECTOR_DIR          data/vectorstore/central
    LEGAL_AI_COLLECTION          statutes
    LEGAL_AI_EMBEDDING_MODEL     all-MiniLM-L6-v2
    LEGAL_AI_MAX_COSINE_DISTANCE 0.35
    LEGAL_AI_DEFAULT_TOP_K       10
    LEGAL_AI_GENERATION_ENABLED  false
    LEGAL_AI_DEMO_MODE           false
    LEGAL_AI_OLLAMA_MODEL        mistral
    OLLAMA_HOST                  http://localhost:11434
"""

import os
from pathlib import Path

# Project root is three levels up from this file:
#   src/legal_ai/config.py  → parents[0]=legal_ai, [1]=src, [2]=project root
_ROOT = Path(__file__).resolve().parents[2]

# ─── Corpus / vectorstore paths ───────────────────────────────────────────────
CORPUS_DIR = Path(
    os.getenv("LEGAL_AI_CORPUS_DIR", str(_ROOT / "data" / "raw" / "central"))
)
VECTOR_DIR = Path(
    os.getenv("LEGAL_AI_VECTOR_DIR", str(_ROOT / "data" / "vectorstore" / "central"))
)
COLLECTION_NAME: str = os.getenv("LEGAL_AI_COLLECTION", "statutes")

# ─── Embedding ────────────────────────────────────────────────────────────────
EMBEDDING_MODEL: str = os.getenv("LEGAL_AI_EMBEDDING_MODEL", "all-MiniLM-L6-v2")

# ─── Retrieval threshold ──────────────────────────────────────────────────────
# Initial baseline threshold — not yet calibrated on a large evaluation set.
# ChromaDB is configured with hnsw:space=cosine; lower distance = more similar.
MAX_COSINE_DISTANCE: float = float(
    os.getenv("LEGAL_AI_MAX_COSINE_DISTANCE", "0.35")
)

# ─── Retrieval default ────────────────────────────────────────────────────────
DEFAULT_TOP_K: int = int(os.getenv("LEGAL_AI_DEFAULT_TOP_K", "10"))

# ─── Generation (optional) ────────────────────────────────────────────────────
GENERATION_ENABLED: bool = (
    os.getenv("LEGAL_AI_GENERATION_ENABLED", "false").lower() == "true"
)
OLLAMA_MODEL: str = os.getenv("LEGAL_AI_OLLAMA_MODEL", "mistral")
OLLAMA_HOST: str = os.getenv("OLLAMA_HOST", "http://localhost:11434")

# ─── Public demo mode ─────────────────────────────────────────────────────────
# When true: evidence-first UI expectations; generation stays off by default;
# frozen Hybrid RRF is the only public retrieval path.
DEMO_MODE: bool = os.getenv("LEGAL_AI_DEMO_MODE", "false").lower() == "true"
if DEMO_MODE:
    GENERATION_ENABLED = False

# ─── Offline demo fixture ─────────────────────────────────────────────────────
FIXTURES_DIR = _ROOT / "fixtures"
SAMPLE_CHUNKS_FILE = FIXTURES_DIR / "sample_chunks.json"
