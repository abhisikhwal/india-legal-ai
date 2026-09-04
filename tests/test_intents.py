"""
test_intents.py — unit tests for app/backend/intents.py (canonical classifier).

All tests run without corpus, vectorstore, or network access.
"""
import pytest
from app.backend.intents import parse_intent, SUPPORTED_INTENTS


# ─── Trailing question-mark bug (Phase 2A fix) ───────────────────────────────

class TestTrailingQuestionMark:
    """Queries with and without '?' must classify identically."""

    @pytest.mark.parametrize("query", [
        "Punishment for theft",
        "Punishment for theft?",
        "PUNISHMENT FOR THEFT",
        "PUNISHMENT FOR THEFT?",
    ])
    def test_punishment_consistent(self, query):
        intent, topic = parse_intent(query)
        assert intent == "punishment", f"Expected 'punishment', got '{intent}' for: {query}"
        assert "theft" in topic.lower()

    @pytest.mark.parametrize("query", [
        "Minimum punishment for theft",
        "Minimum punishment for theft?",
    ])
    def test_penalty_min_consistent(self, query):
        intent, _ = parse_intent(query)
        assert intent == "penalty_min"

    @pytest.mark.parametrize("query", [
        "Maximum punishment for murder",
        "What is the maximum punishment for murder?",
    ])
    def test_penalty_max_consistent(self, query):
        intent, _ = parse_intent(query)
        assert intent == "penalty_max"

    @pytest.mark.parametrize("query", [
        "Definition of robbery",
        "Definition of robbery?",
    ])
    def test_definition_consistent(self, query):
        intent, _ = parse_intent(query)
        assert intent == "definition"

    @pytest.mark.parametrize("query", [
        "What constitutes theft",
        "What constitutes theft?",
    ])
    def test_scope_consistent(self, query):
        intent, _ = parse_intent(query)
        assert intent == "offence_scope"


# ─── Case-insensitivity ───────────────────────────────────────────────────────

class TestCaseInsensitive:
    def test_all_caps(self):
        intent, _ = parse_intent("PUNISHMENT FOR MURDER?")
        assert intent == "punishment"

    def test_mixed_case(self):
        intent, _ = parse_intent("PuNiShMeNt FoR ThEfT")
        assert intent == "punishment"

    def test_definition_caps(self):
        intent, _ = parse_intent("DEFINITION OF ROBBERY")
        assert intent == "definition"


# ─── Each active intent ───────────────────────────────────────────────────────

class TestAllIntents:
    def test_punishment(self):
        assert parse_intent("punishment for theft")[0] == "punishment"

    def test_penalty_min(self):
        assert parse_intent("minimum punishment for theft")[0] == "penalty_min"

    def test_penalty_max(self):
        assert parse_intent("maximum punishment for murder")[0] == "penalty_max"

    def test_penalty_range(self):
        assert parse_intent("penalty range for rape")[0] == "penalty_range"

    def test_definition(self):
        assert parse_intent("definition of robbery")[0] == "definition"

    def test_offence_scope(self):
        assert parse_intent("what constitutes extortion")[0] == "offence_scope"

    def test_statute_text(self):
        intent, topic = parse_intent("text of section 379 of ipc_1860")
        assert intent == "statute_text"
        assert "379" in topic
        assert "ipc_1860" in topic

    def test_procedure(self):
        assert parse_intent("how to file an FIR")[0] == "procedure"
        assert parse_intent("procedure for filing a complaint")[0] == "procedure"

    def test_bail(self):
        assert parse_intent("bail conditions for bailable offence")[0] == "bail"
        assert parse_intent("procedure for bail in non-bailable offence")[0] == "bail"

    def test_fallback_rag(self):
        # These should NOT match any specific intent
        assert parse_intent("what are fundamental rights")[0] == "rag"
        assert parse_intent("how does the constitution work")[0] == "rag"

    def test_all_intents_reachable(self):
        """Every string in SUPPORTED_INTENTS can actually be returned."""
        reachable = set()
        probes = [
            "punishment for theft",
            "minimum punishment for theft",
            "maximum punishment for murder",
            "penalty range for rape",
            "definition of robbery",
            "what constitutes extortion",
            "text of section 1",
            "how to file a complaint",
            "bail conditions",
            "general legal question",
        ]
        for q in probes:
            intent, _ = parse_intent(q)
            reachable.add(intent)
        for si in SUPPORTED_INTENTS:
            assert si in reachable, f"Intent '{si}' is listed but never returned"


# ─── Fallback behaviour ───────────────────────────────────────────────────────

class TestFallback:
    def test_empty_string(self):
        intent, topic = parse_intent("")
        assert intent == "rag"
        assert topic == ""

    def test_nonsense_query(self):
        intent, _ = parse_intent("xyzzy foo bar baz")
        assert intent == "rag"

    def test_single_word(self):
        intent, _ = parse_intent("murder")
        assert intent == "rag"


# ─── Topic extraction ─────────────────────────────────────────────────────────

class TestTopicExtraction:
    def test_punishment_topic(self):
        _, topic = parse_intent("punishment for theft")
        assert topic == "theft"

    def test_punishment_topic_with_question_mark(self):
        _, topic = parse_intent("punishment for theft?")
        assert topic == "theft"

    def test_definition_topic(self):
        _, topic = parse_intent("definition of robbery")
        assert topic == "robbery"

    def test_statute_text_topic_with_code(self):
        _, topic = parse_intent("text of section 379 of ipc_1860")
        assert "379" in topic
        assert "ipc_1860" in topic

    def test_statute_text_topic_without_code(self):
        _, topic = parse_intent("text of section 379")
        assert topic == "379"


# ─── Ambiguous / edge cases ──────────────────────────────────────────────────

class TestAmbiguous:
    def test_define_without_of_is_rag(self):
        """'define theft' (no 'of') should fall to rag, not definition."""
        intent, _ = parse_intent("define theft")
        assert intent == "rag"

    def test_define_murder_is_rag(self):
        intent, _ = parse_intent("Define murder")
        assert intent == "rag"

    def test_bail_in_procedure_query(self):
        """'procedure for bail' should be bail, not procedure."""
        intent, _ = parse_intent("procedure for bail in non-bailable offence")
        assert intent == "bail"
