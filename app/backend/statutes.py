# app/backend/statutes.py
# ─── Compatibility shim ───────────────────────────────────────────────────────
# Canonical implementation lives in legal_ai.ingestion (Phase 2B).
# This module re-exports all public symbols so existing imports continue to work.
#
#   from app.backend.statutes import chunk_pdf, build_vectorstore  ← still works
#   from legal_ai.ingestion import chunk_pdf                       ← preferred
# ─────────────────────────────────────────────────────────────────────────────
from legal_ai.ingestion.chunker import (  # noqa: F401
    chunk_pdf,
    clean_text,
    clean_title,
    detect_doc_type,
    SECTION_RE,
)
from legal_ai.ingestion.indexer import (  # noqa: F401
    build_vectorstore,
    load_vectorstore,
    load_chunks,
    RAW_DIR,
    VECTOR_DIR,
)
