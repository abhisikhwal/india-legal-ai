"""
Tests for the four-stage retrieval chain (legal_ai.retrieval.chain).

Each of the four hops (definition, punishment, procedure, safeguards) is
an independent augmented query — not chained reasoning over prior results.
All retrieval calls are mocked so these tests run without a vectorstore,
Ollama, or internet connection.
"""
from unittest.mock import patch
import pandas as pd
import pytest

from legal_ai.retrieval.chain import chain_retrieve_legal_info


# ─── Helpers ─────────────────────────────────────────────────────────────────

def _make_df(rows):
    """Build a small result DataFrame matching the schema from retrieve_statutes."""
    return pd.DataFrame(rows, columns=["code", "section", "title", "text", "source", "score"])


_SAMPLE_ROW = dict(
    code="ipc_1860",
    section="300",
    title="Murder",
    text="Whoever commits murder shall be punished.",
    source="semantic",
    score=0.91,
)


# ─── Basic structure tests ────────────────────────────────────────────────────

def test_chain_returns_four_keys():
    """Result must have exactly the four expected hop keys."""
    with patch("legal_ai.retrieval.chain.retrieve_statutes", return_value=pd.DataFrame()):
        result = chain_retrieve_legal_info("murder")
    assert set(result.keys()) == {"definition", "punishment", "procedure", "safeguards"}


def test_chain_empty_when_no_results():
    """All hops must be empty lists when retrieval returns nothing."""
    with patch("legal_ai.retrieval.chain.retrieve_statutes", return_value=pd.DataFrame()):
        result = chain_retrieve_legal_info("murder")
    for key in ("definition", "punishment", "procedure", "safeguards"):
        assert result[key] == [], f"Expected empty list for hop '{key}'"


def test_chain_populates_all_hops():
    """When retrieval succeeds, all four hops must contain non-empty lists."""
    mock_df = _make_df([_SAMPLE_ROW])
    with patch("legal_ai.retrieval.chain.retrieve_statutes", return_value=mock_df):
        result = chain_retrieve_legal_info("murder")
    for key in ("definition", "punishment", "procedure", "safeguards"):
        assert len(result[key]) > 0, f"Expected non-empty results for hop '{key}'"


def test_chain_result_rows_are_dicts():
    """Each hop result must be a list of plain dicts (serialisable)."""
    mock_df = _make_df([_SAMPLE_ROW])
    with patch("legal_ai.retrieval.chain.retrieve_statutes", return_value=mock_df):
        result = chain_retrieve_legal_info("murder")
    for key, rows in result.items():
        for row in rows:
            assert isinstance(row, dict), f"Row in '{key}' hop is not a dict: {type(row)}"


def test_chain_result_dict_schema():
    """Each result dict must include the expected field names."""
    mock_df = _make_df([_SAMPLE_ROW])
    with patch("legal_ai.retrieval.chain.retrieve_statutes", return_value=mock_df):
        result = chain_retrieve_legal_info("punishment for theft")
    for key, rows in result.items():
        for row in rows:
            for field in ("code", "section", "score"):
                assert field in row, f"Field '{field}' missing in hop '{key}' result row"


# ─── Four-hop query augmentation tests ───────────────────────────────────────

def test_chain_makes_four_retrieve_calls():
    """Exactly four retrieve_statutes calls must be made (one per hop)."""
    mock_df = _make_df([_SAMPLE_ROW])
    with patch("legal_ai.retrieval.chain.retrieve_statutes", return_value=mock_df) as mock_r:
        chain_retrieve_legal_info("theft")
    assert mock_r.call_count == 4, (
        f"Expected 4 retrieve calls (definition, punishment, procedure, safeguards); "
        f"got {mock_r.call_count}"
    )


def test_chain_augments_query_per_hop():
    """Each hop must pass a different augmented query (not the bare question)."""
    calls_seen: list[str] = []

    def capturing_retrieve(query: str, top_k: int = 5):
        calls_seen.append(query)
        return _make_df([_SAMPLE_ROW])

    with patch("legal_ai.retrieval.chain.retrieve_statutes", side_effect=capturing_retrieve):
        chain_retrieve_legal_info("rape")

    assert len(calls_seen) == 4
    # Verify query augmentation: each augmented query must contain the base question
    for q in calls_seen:
        assert "rape" in q, f"Base question not found in augmented query: {q!r}"
    # Verify they differ from each other
    unique_queries = set(calls_seen)
    assert len(unique_queries) == 4, (
        f"All four hops must use distinct augmented queries; got: {calls_seen}"
    )


def test_chain_definition_hop_contains_definition_keyword():
    calls_seen: list[str] = []

    def capturing_retrieve(query: str, top_k: int = 5):
        calls_seen.append(query)
        return _make_df([_SAMPLE_ROW])

    with patch("legal_ai.retrieval.chain.retrieve_statutes", side_effect=capturing_retrieve):
        chain_retrieve_legal_info("robbery")

    assert any("definition" in q.lower() for q in calls_seen), (
        "Expected at least one hop to augment with 'definition'; queries seen: " + str(calls_seen)
    )


def test_chain_punishment_hop_contains_punishment_keyword():
    calls_seen: list[str] = []

    def capturing_retrieve(query: str, top_k: int = 5):
        calls_seen.append(query)
        return _make_df([_SAMPLE_ROW])

    with patch("legal_ai.retrieval.chain.retrieve_statutes", side_effect=capturing_retrieve):
        chain_retrieve_legal_info("robbery")

    assert any("punishment" in q.lower() for q in calls_seen), (
        "Expected at least one hop to augment with 'punishment'; queries seen: " + str(calls_seen)
    )


# ─── Error resilience ─────────────────────────────────────────────────────────

def test_chain_resilient_to_retrieval_exception():
    """If retrieve_statutes raises, the hop must silently return an empty list."""
    def raising_retrieve(query: str, top_k: int = 5):
        raise RuntimeError("simulated retrieval failure")

    with patch("legal_ai.retrieval.chain.retrieve_statutes", side_effect=raising_retrieve):
        result = chain_retrieve_legal_info("murder")

    for key in ("definition", "punishment", "procedure", "safeguards"):
        assert result[key] == [], f"Expected empty list for failed hop '{key}'"


def test_chain_resilient_to_none_result():
    """If retrieve_statutes returns None, the hop must safely return an empty list."""
    with patch("legal_ai.retrieval.chain.retrieve_statutes", return_value=None):
        result = chain_retrieve_legal_info("murder")

    for key in result:
        assert result[key] == []


# ─── Shim backward-compatibility ─────────────────────────────────────────────

def test_shim_imports_from_canonical():
    """app.backend.chain_retrieval shim must re-export the canonical function."""
    from app.backend.chain_retrieval import chain_retrieve_legal_info as shim_fn
    assert shim_fn is chain_retrieve_legal_info, (
        "Shim must point to the same object as the canonical implementation."
    )
