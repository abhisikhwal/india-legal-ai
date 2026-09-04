# app/backend/query_handler.py
# ─── PURE COMPATIBILITY SHIM (Phase 2B) ──────────────────────────────────────
# Canonical implementation has moved to:
#   src/legal_ai/generation/handler.py
#
# This module re-exports the public surface so existing callers continue to
# work without modification:
#   from app.backend.query_handler import ask_with_context
# ─────────────────────────────────────────────────────────────────────────────

from legal_ai.generation.handler import ask_with_context  # noqa: F401

__all__ = ["ask_with_context"]
