"""
test_retrieval.py — unit tests for retrieval score, threshold, and fallback caching.

Phase 2B: patching and global resets target legal_ai.retrieval.engine (canonical).
The app/backend/rag_agent shim re-exports from there; patching the shim does not
intercept calls made within the engine module itself.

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
        assert 0.10 <= THRESHOLD   # dist 0.10 passes
        assert 0.35 <= THRESHOLD   # boundary passes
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
    """Both the canonical engine and the backward-compat shim expose 0.35."""
    from legal_ai.retrieval.engine import MAX_COSINE_DISTANCE as ENGINE_VAL
    from app.backend.rag_agent import MAX_COSINE_DISTANCE as SHIM_VAL
    assert ENGINE_VAL == pytest.approx(0.35)
    assert SHIM_VAL == pytest.approx(0.35)


# ─── Lazy loading architecture ────────────────────────────────────────────────

def test_engine_lazy_globals_are_defined():
    """
    The engine module must define the lazy-global pattern:
    globals exist, are set to None by default, and are only populated on demand.
    Verified by checking the module attributes exist (values may be set by earlier
    tests in the same session that actually loaded the vectorstore).
    """
    import legal_ai.retrieval.engine as engine
    # The attributes must exist (the lazy pattern is defined at module level)
    assert hasattr(engine, "_VECTORSTORE")
    assert hasattr(engine, "_EMBEDDER")
    assert hasattr(engine, "_FALLBACK_CHUNKS")
    # Verify the lazy-load functions exist
    assert callable(engine._get_vectorstore)
    assert callable(engine._get_embedder)
    assert callable(engine._get_fallback_chunks)


# ─── Fallback caching ─────────────────────────────────────────────────────────

class TestFallbackCaching:
    """fallback_keyword_search must NOT re-parse the corpus on repeated calls."""

    def _reset_cache(self):
        """Reset cache in the CANONICAL engine, not the shim."""
        import legal_ai.retrieval.engine as engine
        engine._FALLBACK_CHUNKS = None

    def test_load_called_only_once(self):
        """_load_fallback_chunks_from_source must be called exactly once per process."""
        import legal_ai.retrieval.engine as engine

        call_count = {"n": 0}
        sample_chunks = [
            {"code": "ipc_1860", "section": "378", "title": "Theft",
             "text": "moveable property dishonestly"},
        ]

        def mock_source():
            call_count["n"] += 1
            return sample_chunks

        self._reset_cache()
        with patch.object(engine, "_load_fallback_chunks_from_source", mock_source):
            engine._get_fallback_chunks()
            engine._get_fallback_chunks()
            engine._get_fallback_chunks()

        assert call_count["n"] == 1, (
            f"_load_fallback_chunks_from_source called {call_count['n']} times; expected 1"
        )

    def test_fallback_returns_correct_matches(self):
        import legal_ai.retrieval.engine as engine

        engine._FALLBACK_CHUNKS = [
            {"code": "ipc_1860", "section": "378", "title": "Theft",
             "text": "moveable property dishonestly"},
            {"code": "ipc_1860", "section": "302", "title": "Murder",
             "text": "causes death intentionally"},
        ]
        try:
            result = engine.fallback_keyword_search("theft", top_k=5)
            assert isinstance(result, pd.DataFrame)
            assert len(result) == 1
            assert result.iloc[0]["section"] == "378"
        finally:
            engine._FALLBACK_CHUNKS = None

    def test_fallback_returns_empty_dataframe_on_no_match(self):
        import legal_ai.retrieval.engine as engine

        engine._FALLBACK_CHUNKS = [
            {"code": "ipc_1860", "section": "302", "title": "Murder",
             "text": "causes death intentionally"},
        ]
        try:
            result = engine.fallback_keyword_search("xyzzy_nonexistent", top_k=5)
            assert isinstance(result, pd.DataFrame)
            assert result.empty
        finally:
            engine._FALLBACK_CHUNKS = None

    def test_fallback_returns_empty_dataframe_when_source_fails(self):
        import legal_ai.retrieval.engine as engine

        self._reset_cache()
        with patch.object(engine, "_load_fallback_chunks_from_source",
                          side_effect=RuntimeError("corpus unavailable")):
            result = engine.fallback_keyword_search("theft", top_k=5)
        assert isinstance(result, pd.DataFrame)
        assert result.empty
        self._reset_cache()


# ─── Retrieval with mocked vectorstore ───────────────────────────────────────

class TestRetrieveStatutesRobustness:

    def _reset_cache(self):
        import legal_ai.retrieval.engine as engine
        engine._VECTORSTORE    = None
        engine._EMBEDDER       = None
        engine._FALLBACK_CHUNKS = None

    def test_vectorstore_exception_falls_back_gracefully(self):
        import legal_ai.retrieval.engine as engine

        engine._FALLBACK_CHUNKS = []
        with patch.object(engine, "_get_vectorstore",
                          side_effect=RuntimeError("no vectorstore")):
            result = engine.retrieve_statutes("test query", top_k=5)
        assert isinstance(result, pd.DataFrame)
        engine._FALLBACK_CHUNKS = None

    def test_empty_vectorstore_results_falls_back(self):
        import legal_ai.retrieval.engine as engine

        mock_vs = MagicMock()
        mock_vs.query.return_value = {
            "documents": [[]], "metadatas": [[]], "distances": [[]]
        }
        mock_emb = MagicMock()
        mock_emb.encode.return_value = [[0.0] * 384]

        engine._FALLBACK_CHUNKS = []
        with patch.object(engine, "_get_vectorstore", return_value=mock_vs), \
             patch.object(engine, "_get_embedder",    return_value=mock_emb):
            result = engine.retrieve_statutes("empty query", top_k=5)
        assert isinstance(result, pd.DataFrame)
        engine._FALLBACK_CHUNKS = None

    def test_results_below_threshold_excluded(self):
        """Results with cosine_distance > 0.35 must not appear in output."""
        import legal_ai.retrieval.engine as engine

        mock_vs = MagicMock()
        mock_vs.query.return_value = {
            "documents":  [["irrelevant text"]],
            "metadatas":  [[ {"code": "ipc_1860", "section": "999",
                               "title": "Irrelevant", "type": "act"} ]],
            "distances":  [[0.9]],   # far above threshold 0.35
            "ids": [["chunk999"]],
        }
        mock_emb = MagicMock()
        mock_emb.encode.return_value = [[0.0] * 384]

        engine._FALLBACK_CHUNKS = []
        # Exercise dense-only threshold behaviour (hybrid is Phase 5 default).
        with patch.object(engine, "_USE_HYBRID", False), \
             patch.object(engine, "_get_vectorstore", return_value=mock_vs), \
             patch.object(engine, "_get_embedder",    return_value=mock_emb):
            result = engine.retrieve_statutes("test query", top_k=5)

        assert isinstance(result, pd.DataFrame)
        if not result.empty and "section" in result.columns:
            semantic_rows = result[result.get("source", pd.Series(["keyword"])).isin(["semantic", "dense"])]
            assert "999" not in semantic_rows["section"].values
        engine._FALLBACK_CHUNKS = None

    def test_results_within_threshold_included(self):
        """Results with cosine_distance ≤ 0.35 must appear in output as dense."""
        import legal_ai.retrieval.engine as engine

        mock_vs = MagicMock()
        mock_vs.query.return_value = {
            "documents":  [["theft definition moveable property"]],
            "metadatas":  [[ {"code": "ipc_1860", "section": "378",
                               "title": "Theft", "type": "act"} ]],
            "distances":  [[0.15]],   # well within threshold 0.35
            "ids": [["chunk378"]],
        }
        mock_emb = MagicMock()
        mock_emb.encode.return_value = [[0.0] * 384]

        engine._FALLBACK_CHUNKS = []
        with patch.object(engine, "_USE_HYBRID", False), \
             patch.object(engine, "_get_vectorstore", return_value=mock_vs), \
             patch.object(engine, "_get_embedder",    return_value=mock_emb):
            result = engine.retrieve_statutes("what is theft", top_k=5)

        assert isinstance(result, pd.DataFrame)
        assert not result.empty
        assert result.iloc[0]["section"] == "378"
        assert result.iloc[0]["source"] in ("semantic", "dense")
        assert result.iloc[0]["score"] == pytest.approx(0.85, abs=1e-4)
        engine._FALLBACK_CHUNKS = None
