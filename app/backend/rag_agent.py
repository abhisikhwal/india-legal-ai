# app/backend/rag_agent.py
# ─── Compatibility shim ───────────────────────────────────────────────────────
# Canonical implementation lives in legal_ai.retrieval.engine (Phase 2B).
# This module re-exports all public symbols so existing imports continue to work.
#
#   from app.backend.rag_agent import answer, retrieve_statutes  ← still works
#   from legal_ai.retrieval.engine import answer                 ← preferred
# ─────────────────────────────────────────────────────────────────────────────
from legal_ai.retrieval.engine import (  # noqa: F401
    retrieve_statutes,
    fallback_keyword_search,
    answer,
    MAX_COSINE_DISTANCE,
    _get_embedder,
    _get_vectorstore,
    _get_fallback_chunks,
    _load_fallback_chunks_from_source,
)
