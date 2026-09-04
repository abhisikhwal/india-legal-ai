"""
test_api.py — unit tests for the consolidated Legal AI API.

The canonical API lives in legal_ai.api.app; app/backend/api.py is a shim.
Tests use FastAPI TestClient + mocked answer() so no vectorstore is required.
"""
import pytest
import pandas as pd
from unittest.mock import patch
from fastapi.testclient import TestClient

# Import the canonical app directly — the shim re-exports the same object
from legal_ai.api.app import app

client = TestClient(app)

_MOCK_DF = pd.DataFrame([{
    "code":    "ipc_1860",
    "section": "378",
    "title":   "Theft",
    "text":    "moveable property dishonestly",
    "source":  "keyword",
    "score":   None,
}])

# ─── /ping ───────────────────────────────────────────────────────────────────

def test_ping():
    response = client.get("/ping")
    assert response.status_code == 200
    assert response.json() == {"message": "pong"}


# ─── /health ─────────────────────────────────────────────────────────────────

def test_health_returns_healthy():
    """GET /health should always return 200 regardless of vectorstore state."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "version" in data
    assert "vectorstore_available" in data


# ─── /intents ────────────────────────────────────────────────────────────────

def test_intents_returns_10_active_intents():
    response = client.get("/intents")
    assert response.status_code == 200
    data = response.json()
    assert data["count"] == 10
    assert isinstance(data["intents"], list)
    assert "punishment" in data["intents"]
    assert "rag" in data["intents"]


# ─── /query validation ────────────────────────────────────────────────────────

def test_query_missing_question_returns_422():
    """POST /query with no body → 422 Unprocessable Entity."""
    response = client.post("/query", json={})
    assert response.status_code == 422


def test_query_wrong_type_returns_422():
    """POST /query with non-string question → 422."""
    response = client.post("/query", json={"question": 12345})
    assert response.status_code == 422


def test_query_malformed_json_returns_422():
    response = client.post(
        "/query",
        content="not-json",
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 422


def test_query_blank_string_returns_422():
    """Blank question is rejected with 422 (schema validator)."""
    response = client.post("/query", json={"question": "   "})
    assert response.status_code == 422


def test_query_top_k_too_large_returns_422():
    """top_k > 20 is rejected."""
    response = client.post("/query", json={"question": "theft", "top_k": 99})
    assert response.status_code == 422


def test_query_top_k_zero_returns_422():
    """top_k < 1 is rejected."""
    response = client.post("/query", json={"question": "theft", "top_k": 0})
    assert response.status_code == 422


# ─── /query success (mocked answer) ──────────────────────────────────────────

def test_query_valid_question_success():
    with patch("legal_ai.api.app.answer", return_value=_MOCK_DF):
        response = client.post("/query", json={"question": "What is theft?"})
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert isinstance(data["results"], list)
    assert len(data["results"]) == 1
    assert data["results"][0]["section"] == "378"


def test_query_top_k_respected():
    """Results should be capped to top_k even if more are returned."""
    big_df = pd.DataFrame([
        {"code": "ipc_1860", "section": str(i), "title": f"Section {i}",
         "text": "text", "source": "semantic", "score": 0.9}
        for i in range(10)
    ])
    with patch("legal_ai.api.app.answer", return_value=big_df):
        response = client.post("/query", json={"question": "theft", "top_k": 3})
    assert response.status_code == 200
    data = response.json()
    assert data["total_results"] == 3


def test_query_empty_results_returns_200():
    with patch("legal_ai.api.app.answer", return_value=pd.DataFrame()):
        response = client.post("/query", json={"question": "nonexistent topic"})
    assert response.status_code == 200
    assert response.json()["results"] == []


def test_query_answer_exception_returns_400():
    with patch("legal_ai.api.app.answer", side_effect=ValueError("bad")):
        response = client.post("/query", json={"question": "trigger error"})
    assert response.status_code == 400


# ─── Response schema ─────────────────────────────────────────────────────────

def test_query_response_has_required_keys():
    with patch("legal_ai.api.app.answer", return_value=_MOCK_DF):
        response = client.post("/query", json={"question": "test"})
    assert response.status_code == 200
    data = response.json()
    for key in ("success", "results", "intent", "topic", "query", "total_results"):
        assert key in data, f"Missing key: {key}"


# ─── Generation-disabled mode ────────────────────────────────────────────────

def test_generation_disabled_raises_runtime_error():
    """generation.handler.ask_with_context must raise RuntimeError when GENERATION_ENABLED=False."""
    import os
    from unittest.mock import patch as _patch

    with _patch.dict(os.environ, {"LEGAL_AI_GENERATION_ENABLED": "false"}):
        # Re-import config so it picks up the env var
        import importlib
        import legal_ai.config as cfg
        importlib.reload(cfg)
        import legal_ai.generation.handler as gh
        importlib.reload(gh)

        with pytest.raises(RuntimeError, match="Generation is disabled"):
            gh.ask_with_context("What is murder?")

    # Restore: reload with default env (no override)
    importlib.reload(cfg)
    importlib.reload(gh)
