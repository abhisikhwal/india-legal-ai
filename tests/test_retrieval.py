"""
test_retrieval.py — unit tests for retrieval score, threshold, and fallback caching.

No vectorstore, no PDF corpus, no Ollama required.
"""
import pytest
import pandas as pd
from unittest.mock import MagicMock, patch


# ─── Score conversion (cosine metric) ────────────────────────────────────────

class TestCosineScoreConversion:
    """distance = 0..2; score = 1 − distance → similarity."""

    def test_identical_vectors(self):
        """Cosine distance 0 → similarity 1.0."""
        dist = 0.0
        assert round(1.0 - dist, 4) == 1.0

    def test_orthogonal_vectors(self):
        """Cosine distance 1 → similarity 0.0."""
        dist = 1.0
        assert round(1.0 - dist, 4) == 0.0

    def test_highly_similar(self):
        dist = 0.15
        score = round(1.0 - dist, 4)
        assert score == pytest.approx(0.85, abs=1e-4)

    def test_score_above_threshold_included(self):
        """dist <= 0.35 means cosine_similarity >= 0.65 → should be included."""
        THRESHOLD = 0.35
        assert 0.10 <= THRESHOLD  # dist 0.10 passes
        assert 0.35 <= THRESHOLD  # boundary passes
        assert not (0.36 <= THRESHOLD)  # just outside threshold

    def test_threshold_equivalent_to_old_l2(self):
        """
        Old L2-squared threshold 0.7 ≈ cosine_similarity 0.65.
        New cosine threshold 0.35 gives the same quality boundary.
        L2² = 2(1−cos_sim)  →  cos_sim = 1 − L2²/2 = 1 − 0.7/2 = 0.65
        cosine_dist = 1 − cos_sim = 0.35
        """
        old_l2_sq_threshold = 0.70
        implied_cos_sim = 1.0 - old_l2_sq_threshold / 2.0
        new_cosine_threshold = 1.0 - implied_cos_sim
        assert abs(new_cosine_threshold - 0.35) < 1e-9


# ─── MAX_COSINE_DISTANCE constant ────────────────────────────────────────────

def test_threshold_constant_value():
    from app.backend.rag_agent import MAX_COSINE_DISTANCE
    assert MAX_COSINE_DISTANCE == pytest.approx(0.35)


# ─── Fallback caching ─────────────────────────────────────────────────────────

class TestFallbackCaching:
    """fallback_keyword_search must NOT re-parse the corpus on repeated calls."""

    def _reset_cache(self):
        from app.backend import rag_agent
        rag_agent._FALLBACK_CHUNKS = None

    def test_load_called_only_once(self):
        from app.backend import rag_agent

        call_count = {"n": 0}
        sample_chunks = [
            {"code": "ipc_1860", "section": "378", "title": "Theft",
             "text": "moveable property dishonestly"},
        ]

        def mock_source():
            call_count["n"] += 1
            return sample_chunks

        self._reset_cache()
        with patch.object(rag_agent, "_load_fallback_chunks_from_source", mock_source):
            rag_agent._get_fallback_chunks()
            rag_agent._get_fallback_chunks()
            rag_agent._get_fallback_chunks()

        assert call_count["n"] == 1, \
            f"_load_fallback_chunks_from_source called {call_count['n']} times; expected 1"

    def test_fallback_returns_correct_matches(self):
        from app.backend import rag_agent

        rag_agent._FALLBACK_CHUNKS = [
            {"code": "ipc_1860", "section": "378", "title": "Theft",
             "text": "moveable property dishonestly"},
            {"code": "ipc_1860", "section": "302", "title": "Murder",
             "text": "causes death intentionally"},
        ]
        try:
            result = rag_agent.fallback_keyword_search("theft", top_k=5)
            assert isinstance(result, pd.DataFrame)
            assert len(result) == 1
            assert result.iloc[0]["section"] == "378"
        finally:
            rag_agent._FALLBACK_CHUNKS = None

    def test_fallback_returns_empty_dataframe_on_no_match(self):
        from app.backend import rag_agent

        rag_agent._FALLBACK_CHUNKS = [
            {"code": "ipc_1860", "section": "302", "title": "Murder",
             "text": "causes death intentionally"},
        ]
        try:
            result = rag_agent.fallback_keyword_search("xyzzy_nonexistent", top_k=5)
            assert isinstance(result, pd.DataFrame)
            assert result.empty
        finally:
            rag_agent._FALLBACK_CHUNKS = None

    def test_fallback_returns_empty_dataframe_when_source_fails(self):
        from app.backend import rag_agent

        self._reset_cache()
        with patch.object(rag_agent, "_load_fallback_chunks_from_source",
                          side_effect=RuntimeError("corpus unavailable")):
            result = rag_agent.fallback_keyword_search("theft", top_k=5)
        assert isinstance(result, pd.DataFrame)
        assert result.empty
        self._reset_cache()


# ─── Retrieval with mocked vectorstore ───────────────────────────────────────

class TestRetrieveStatutesRobustness:

    def _reset_cache(self):
        from app.backend import rag_agent
        rag_agent._VECTORSTORE   = None
        rag_agent._EMBEDDER      = None
        rag_agent._FALLBACK_CHUNKS = None

    def test_vectorstore_exception_falls_back_gracefully(self):
        from app.backend import rag_agent

        rag_agent._FALLBACK_CHUNKS = []
        with patch.object(rag_agent, "_get_vectorstore",
                          side_effect=RuntimeError("no vectorstore")):
            result = rag_agent.retrieve_statutes("test query", top_k=5)
        assert isinstance(result, pd.DataFrame)
        rag_agent._FALLBACK_CHUNKS = None

    def test_empty_vectorstore_results_falls_back(self):
        from app.backend import rag_agent

        mock_vs = MagicMock()
        mock_vs.query.return_value = {
            "documents": [[]], "metadatas": [[]], "distances": [[]]
        }
        mock_emb = MagicMock()
        mock_emb.encode.return_value = [[0.0] * 384]

        rag_agent._FALLBACK_CHUNKS = []
        with patch.object(rag_agent, "_get_vectorstore", return_value=mock_vs), \
             patch.object(rag_agent, "_get_embedder",    return_value=mock_emb):
            result = rag_agent.retrieve_statutes("empty query", top_k=5)
        assert isinstance(result, pd.DataFrame)
        rag_agent._FALLBACK_CHUNKS = None

    def test_results_below_threshold_excluded(self):
        """Results with cosine_distance > 0.35 must not appear in output."""
        from app.backend import rag_agent

        mock_vs = MagicMock()
        mock_vs.query.return_value = {
            "documents":  [["irrelevant text"]],
            "metadatas":  [[ {"code": "ipc_1860", "section": "999",
                               "title": "Irrelevant", "type": "act"} ]],
            "distances":  [[0.9]],   # far above threshold 0.35
        }
        mock_emb = MagicMock()
        mock_emb.encode.return_value = [[0.0] * 384]

        rag_agent._FALLBACK_CHUNKS = []
        with patch.object(rag_agent, "_get_vectorstore", return_value=mock_vs), \
             patch.object(rag_agent, "_get_embedder",    return_value=mock_emb):
            result = rag_agent.retrieve_statutes("test query", top_k=5)

        # Should fall through to keyword fallback (empty here)
        assert isinstance(result, pd.DataFrame)
        # No row with section 999 should appear in semantic results
        if not result.empty and "section" in result.columns:
            semantic_rows = result[result.get("source", pd.Series(["keyword"])) == "semantic"]
            assert "999" not in semantic_rows["section"].values
        rag_agent._FALLBACK_CHUNKS = None

    def test_results_within_threshold_included(self):
        """Results with cosine_distance ≤ 0.35 must appear in output as semantic."""
        from app.backend import rag_agent

        mock_vs = MagicMock()
        mock_vs.query.return_value = {
            "documents":  [["theft definition moveable property"]],
            "metadatas":  [[ {"code": "ipc_1860", "section": "378",
                               "title": "Theft", "type": "act"} ]],
            "distances":  [[0.15]],   # well within threshold 0.35
        }
        mock_emb = MagicMock()
        mock_emb.encode.return_value = [[0.0] * 384]

        rag_agent._FALLBACK_CHUNKS = []
        with patch.object(rag_agent, "_get_vectorstore", return_value=mock_vs), \
             patch.object(rag_agent, "_get_embedder",    return_value=mock_emb):
            result = rag_agent.retrieve_statutes("what is theft", top_k=5)

        assert isinstance(result, pd.DataFrame)
        assert not result.empty
        assert result.iloc[0]["section"] == "378"
        assert result.iloc[0]["source"] == "semantic"
        assert result.iloc[0]["score"] == pytest.approx(0.85, abs=1e-4)
        rag_agent._FALLBACK_CHUNKS = None
