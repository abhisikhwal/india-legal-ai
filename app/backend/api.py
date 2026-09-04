# app/backend/api.py
# ─── Compatibility shim ───────────────────────────────────────────────────────
# Canonical API lives in legal_ai.api.app (Phase 2B).
# This module re-exports the FastAPI app so existing imports continue to work.
#
#   from app.backend.api import app  ← still works
#   from legal_ai.api.app import app ← preferred
# ─────────────────────────────────────────────────────────────────────────────
from legal_ai.api.app import app  # noqa: F401
from legal_ai.retrieval.engine import answer  # noqa: F401  (used in tests via monkeypatch)
