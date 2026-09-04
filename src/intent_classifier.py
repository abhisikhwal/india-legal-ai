# src/intent_classifier.py
# ─── Compatibility shim ───────────────────────────────────────────────────────
# Canonical implementation lives in legal_ai.intents.classifier (Phase 2B).
# ─────────────────────────────────────────────────────────────────────────────
from legal_ai.intents.classifier import (  # noqa: F401
    parse_intent,
    SUPPORTED_INTENTS,
    INTENT_DESCRIPTIONS,
)
from typing import Tuple


class IntentClassifier:
    """Thin wrapper — delegates to legal_ai.intents.classifier.parse_intent."""

    def classify_intent(self, question: str) -> Tuple[str, str]:
        return parse_intent(question)

    def get_supported_intents(self) -> list:
        return list(SUPPORTED_INTENTS)

    def get_intent_description(self, intent: str) -> str:
        return INTENT_DESCRIPTIONS.get(intent, "")
