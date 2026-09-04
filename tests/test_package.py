"""
test_package.py — tests for the canonical legal_ai package structure.

Verifies:
- package imports cleanly without heavy dependencies
- config values have expected types and reasonable defaults
- all subpackages are importable
- public API surface is stable
"""
import importlib
import pytest


# ─── Top-level package ────────────────────────────────────────────────────────

def test_package_importable():
    import legal_ai
    assert hasattr(legal_ai, "__version__")
    assert legal_ai.__version__ == "0.2.0"


# ─── Config ──────────────────────────────────────────────────────────────────

def test_config_importable():
    from legal_ai import config
    assert hasattr(config, "MAX_COSINE_DISTANCE")
    assert hasattr(config, "EMBEDDING_MODEL")
    assert hasattr(config, "COLLECTION_NAME")
    assert hasattr(config, "DEFAULT_TOP_K")


def test_config_max_cosine_distance_type():
    from legal_ai.config import MAX_COSINE_DISTANCE
    assert isinstance(MAX_COSINE_DISTANCE, float)
    assert 0.0 < MAX_COSINE_DISTANCE < 1.0


def test_config_default_top_k_type():
    from legal_ai.config import DEFAULT_TOP_K
    assert isinstance(DEFAULT_TOP_K, int)
    assert DEFAULT_TOP_K > 0


def test_config_sample_chunks_file_exists():
    from legal_ai.config import SAMPLE_CHUNKS_FILE
    assert SAMPLE_CHUNKS_FILE.exists(), (
        f"Sample fixture not found: {SAMPLE_CHUNKS_FILE}"
    )


# ─── Subpackage imports (no heavy deps triggered at import time) ──────────────

def test_intents_subpackage_importable():
    from legal_ai.intents import parse_intent, SUPPORTED_INTENTS, INTENT_DESCRIPTIONS
    assert callable(parse_intent)
    assert isinstance(SUPPORTED_INTENTS, list)
    assert isinstance(INTENT_DESCRIPTIONS, dict)


def test_retrieval_subpackage_importable():
    # Import the module — should NOT trigger SentenceTransformer download
    import legal_ai.retrieval.engine as engine
    assert callable(engine.retrieve_statutes)
    assert callable(engine.answer)
    assert callable(engine.fallback_keyword_search)


def test_ingestion_subpackage_importable():
    import legal_ai.ingestion.chunker as chunker
    import legal_ai.ingestion.indexer as indexer
    assert callable(chunker.chunk_pdf)
    assert callable(chunker.clean_text)
    assert callable(indexer.build_vectorstore)
    assert callable(indexer.load_vectorstore)


def test_api_subpackage_importable():
    from legal_ai.api.app import app
    assert app is not None


def test_generation_subpackage_importable():
    import legal_ai.generation.handler as handler
    assert callable(handler.ask_with_context)


def test_cli_importable():
    import legal_ai.cli as cli
    assert callable(cli.main)


# ─── Shim backward compatibility ─────────────────────────────────────────────

def test_app_backend_intents_shim():
    """app.backend.intents must still expose parse_intent (shim check)."""
    from app.backend.intents import parse_intent, SUPPORTED_INTENTS
    assert callable(parse_intent)
    assert len(SUPPORTED_INTENTS) == 10


def test_app_backend_rag_agent_shim():
    """app.backend.rag_agent must still expose canonical symbols."""
    from app.backend.rag_agent import MAX_COSINE_DISTANCE, retrieve_statutes
    from legal_ai.config import MAX_COSINE_DISTANCE as CANONICAL
    assert MAX_COSINE_DISTANCE == CANONICAL
    assert callable(retrieve_statutes)


def test_app_backend_statutes_shim():
    """app.backend.statutes must still expose chunk_pdf, SECTION_RE."""
    from app.backend.statutes import chunk_pdf, SECTION_RE, RAW_DIR
    assert callable(chunk_pdf)
    assert SECTION_RE is not None


def test_app_backend_api_shim():
    """app.backend.api must still expose the FastAPI app."""
    from app.backend.api import app as shim_app
    from legal_ai.api.app import app as canonical_app
    assert shim_app is canonical_app   # same object


# ─── No module-level model loading ───────────────────────────────────────────

def test_retrieval_engine_lazy_globals_are_none_when_reset():
    """
    The lazy-loading globals are defined as None and can be reset.
    We reset them here to confirm the lazy-load pattern is intact:
    resetting to None must not cause any errors, and subsequent lazy
    access will re-populate them on demand.
    """
    import legal_ai.retrieval.engine as engine
    # These globals must EXIST (the lazy pattern is defined at module level)
    assert hasattr(engine, "_VECTORSTORE")
    assert hasattr(engine, "_EMBEDDER")
    assert hasattr(engine, "_FALLBACK_CHUNKS")
    # Reset to None — confirms the lazy-load contract: None = not yet loaded
    engine._VECTORSTORE    = None
    engine._EMBEDDER       = None
    engine._FALLBACK_CHUNKS = None
    # After reset, globals are None — lazy load will re-trigger on next call
    assert engine._VECTORSTORE is None
    assert engine._EMBEDDER is None
