"""
IntentClassifier — thin wrapper over the canonical intent classifier.

Phase 2A: This class now DELEGATES to app.backend.intents.parse_intent()
so that there is exactly ONE canonical intent-classification implementation.

The 21-pattern src-only classifier has been retired; all intent logic lives
in app/backend/intents.py.  This wrapper is kept for backward compatibility
with src/query_processor.py and src/api.py.
"""

from typing import Tuple
from app.backend.intents import (
    parse_intent,
    SUPPORTED_INTENTS,
    INTENT_DESCRIPTIONS,
)


class IntentClassifier:
    """
    Classifies legal queries into intent categories.

    Delegates to the canonical classifier in app.backend.intents.
    """

    def classify_intent(self, question: str) -> Tuple[str, str]:
        """
        Classify a legal query into (intent, topic).

        Args:
            question: The legal question to classify.

        Returns:
            (intent, topic) — same contract as app.backend.intents.parse_intent().
        """
        return parse_intent(question)

    def get_supported_intents(self) -> list:
        """Return all supported intent names."""
        return list(SUPPORTED_INTENTS)

    def get_intent_description(self, intent: str) -> str:
        """Return a human-readable description for an intent."""
        return INTENT_DESCRIPTIONS.get(intent, "Unknown intent")
