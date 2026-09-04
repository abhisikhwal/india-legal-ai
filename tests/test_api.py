"""
test_api.py — unit tests for app/backend/api.py endpoints.

Uses FastAPI TestClient + mocked answer() so no vectorstore is required.
"""
import pytest
import pandas as pd
from unittest.mock import patch
from fastapi.testclient import TestClient

from app.backend.api import app

client = TestClient(app)


# ─── /ping ───────────────────────────────────────────────────────────────────

def test_ping():
    response = client.get("/ping")
    assert response.status_code == 200
    assert response.json() == {"message": "pong"}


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


# ─── /query success (mocked answer) ──────────────────────────────────────────

_MOCK_DF = pd.DataFrame([{
    "code":    "ipc_1860",
    "section": "378",
    "title":   "Theft",
    "text":    "moveable property dishonestly",
    "source":  "keyword",
    "score":   None,
}])


def test_query_valid_question_success():
    with patch("app.backend.api.answer", return_value=_MOCK_DF):
        response = client.post("/query", json={"question": "What is theft?"})
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert isinstance(data["results"], list)
    assert len(data["results"]) == 1
    assert data["results"][0]["section"] == "378"


def test_query_empty_string_returns_200():
    """Empty string is a valid string; API should not crash."""
    with patch("app.backend.api.answer", return_value=pd.DataFrame()):
        response = client.post("/query", json={"question": ""})
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["results"] == []


def test_query_empty_results_returns_200():
    with patch("app.backend.api.answer", return_value=pd.DataFrame()):
        response = client.post("/query", json={"question": "nonexistent topic"})
    assert response.status_code == 200
    assert response.json()["results"] == []


def test_query_answer_exception_returns_400():
    with patch("app.backend.api.answer", side_effect=ValueError("bad")):
        response = client.post("/query", json={"question": "trigger error"})
    assert response.status_code == 400


# ─── Response schema ─────────────────────────────────────────────────────────

def test_query_response_has_required_keys():
    with patch("app.backend.api.answer", return_value=_MOCK_DF):
        response = client.post("/query", json={"question": "test"})
    assert response.status_code == 200
    data = response.json()
    for key in ("success", "results"):
        assert key in data, f"Missing key: {key}"
