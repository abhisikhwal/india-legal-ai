"""
conftest.py — shared pytest fixtures for India Legal AI tests.

All fixtures are designed to be FAST and require NO external services:
  - No real PDF corpus
  - No Ollama / OpenAI
  - No internet
  - No real ChromaDB vectorstore
"""
import sys
from pathlib import Path
import pytest
import pandas as pd

# Ensure project root is on sys.path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


@pytest.fixture
def tiny_chunks():
    """Three minimal statute chunks for use in unit tests."""
    return [
        {"code": "ipc_1860",    "section": "378", "title": "Theft",
         "text": "moveable property dishonestly without consent"},
        {"code": "ipc_1860",    "section": "302", "title": "Punishment for murder",
         "text": "whoever commits murder shall be punished with death"},
        {"code": "crpc_1973",   "section": "154", "title": "Information to police",
         "text": "every information relating to cognizable offence shall be registered"},
    ]


@pytest.fixture
def tiny_df(tiny_chunks):
    """DataFrame version of tiny_chunks for retrieval tests."""
    rows = [
        {**c, "source": "keyword", "score": None}
        for c in tiny_chunks
    ]
    return pd.DataFrame(rows)
