# app/backend/chain_retrieval.py
# ─── PURE COMPATIBILITY SHIM (Phase 2B) ──────────────────────────────────────
# Canonical implementation has moved to:
#   src/legal_ai/retrieval/chain.py
#
# This module re-exports the public surface so existing callers continue to
# work without modification:
#   from app.backend.chain_retrieval import chain_retrieve_legal_info
# ─────────────────────────────────────────────────────────────────────────────

from legal_ai.retrieval.chain import chain_retrieve_legal_info  # noqa: F401

__all__ = ["chain_retrieve_legal_info"]
