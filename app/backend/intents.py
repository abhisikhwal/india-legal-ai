# app/backend/intents.py
# ─── Compatibility shim ───────────────────────────────────────────────────────
# Canonical implementation lives in legal_ai.intents.classifier (Phase 2B).
# This module re-exports all public symbols so existing imports continue to work.
#
#   from app.backend.intents import parse_intent          ← still works
#   from legal_ai.intents.classifier import parse_intent  ← preferred
# ─────────────────────────────────────────────────────────────────────────────
from legal_ai.intents.classifier import (  # noqa: F401
    parse_intent,
    SUPPORTED_INTENTS,
    INTENT_DESCRIPTIONS,
    MIN_PEN_RE,
    MAX_PEN_RE,
    PEN_RANGE_RE,
    PUN_RE,
    DEF_RE,
    SCOPE_RE,
    STATUTE_RE,
    BAIL_RE,
    PROCEDURE_RE,
)
