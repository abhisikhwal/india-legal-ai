"""
test_demo.py — tests for the offline sample demo.

Verifies:
- fixture file exists and has expected structure
- fixture chunks cover key intent categories
- CLI demo command runs without error
- demo uses real intent routing (not hardcoded)
- no network / vectorstore / Ollama required
"""
import json
import pytest
from pathlib import Path


@pytest.fixture
def sample_chunks():
    from legal_ai.config import SAMPLE_CHUNKS_FILE
    with open(SAMPLE_CHUNKS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


# ─── Fixture structure ────────────────────────────────────────────────────────

def test_fixture_file_exists():
    from legal_ai.config import SAMPLE_CHUNKS_FILE
    assert SAMPLE_CHUNKS_FILE.exists()


def test_fixture_has_minimum_chunks(sample_chunks):
    assert len(sample_chunks) >= 10, "Fixture should have at least 10 chunks"


def test_fixture_chunks_have_required_fields(sample_chunks):
    required = {"code", "section", "title", "text", "source"}
    for chunk in sample_chunks:
        missing = required - set(chunk.keys())
        assert not missing, f"Chunk missing fields: {missing}"


def test_fixture_all_labeled_sample(sample_chunks):
    """Every fixture chunk must be clearly marked SAMPLE_FIXTURE."""
    for chunk in sample_chunks:
        assert chunk["source"] == "SAMPLE_FIXTURE", (
            f"Chunk {chunk['code']}§{chunk['section']} not labeled SAMPLE_FIXTURE"
        )


def test_fixture_covers_punishment_for_theft(sample_chunks):
    """IPC 379 (punishment of theft) should be present."""
    theft_punish = [
        c for c in sample_chunks
        if c["code"] == "ipc_1860" and c["section"] == "379"
    ]
    assert theft_punish, "Fixture should contain ipc_1860 § 379"


def test_fixture_covers_murder(sample_chunks):
    murder = [c for c in sample_chunks if c["section"] == "302"]
    assert murder, "Fixture should contain § 302 (murder)"


def test_fixture_covers_bail(sample_chunks):
    bail = [c for c in sample_chunks if "bail" in c["title"].lower()]
    assert bail, "Fixture should contain a bail-related section"


def test_fixture_covers_fir(sample_chunks):
    fir = [c for c in sample_chunks if "154" in c["section"]]
    assert fir, "Fixture should contain CrPC § 154 (FIR)"


def test_fixture_covers_constitution(sample_chunks):
    const = [c for c in sample_chunks if c["code"] == "constitution"]
    assert const, "Fixture should include Constitution sections"


# ─── Intent routing uses real logic ──────────────────────────────────────────

def test_demo_intent_routing_is_real():
    """Demo queries go through the real parse_intent function."""
    from legal_ai.intents.classifier import parse_intent

    cases = [
        ("What is the punishment for theft?", "punishment"),
        ("Define robbery",                    "rag"),        # bare define → rag
        ("Bail conditions for bailable",      "bail"),
        ("How to file an FIR?",               "procedure"),
    ]
    for query, expected_intent in cases:
        intent, _ = parse_intent(query)
        assert intent == expected_intent, (
            f"Query '{query}': expected {expected_intent!r}, got {intent!r}"
        )


# ─── CLI demo runs without corpus / vectorstore ───────────────────────────────

def test_cli_demo_runs(capsys):
    """legal-ai demo should complete without raising and print fixture data."""
    from legal_ai.cli import cmd_demo

    class _Args:
        pass

    cmd_demo(_Args())
    captured = capsys.readouterr()
    assert "OFFLINE SAMPLE DEMO" in captured.out
    assert "SAMPLE_FIXTURE" not in captured.out   # source label not echoed to user
    # At least one fixture section should have been shown
    assert "ipc_1860" in captured.out.lower() or "crpc" in captured.out.lower()
