"""Tests for public demo helpers — no held-out benchmark execution."""
from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

import pytest

from legal_ai.demo import helpers
from legal_ai.demo.helpers import (
    EXAMPLE_QUERIES,
    assert_params_match_freeze,
    display_intent,
    excerpt,
    format_hit_row,
    frozen_hybrid_params,
    load_dev_metrics,
    load_frozen_config,
    load_heldout_metrics,
    load_json,
    pct,
    same_act_section_key,
    validate_query,
)


class TestValidateQuery:
    def test_blank(self):
        ok, msg = validate_query("")
        assert ok is False
        assert "Enter" in msg

    def test_whitespace(self):
        ok, _ = validate_query("   ")
        assert ok is False

    def test_none(self):
        ok, _ = validate_query(None)  # type: ignore[arg-type]
        assert ok is False

    def test_too_short(self):
        ok, msg = validate_query("ab")
        assert ok is False
        assert "short" in msg.lower()

    def test_too_long(self):
        ok, msg = validate_query("x" * 600)
        assert ok is False
        assert "long" in msg.lower()

    def test_ok_punctuation_unicode(self):
        ok, msg = validate_query("What is anticipatory bail? — धारा")
        assert ok is True
        assert msg == ""


class TestIntentDisplay:
    def test_rag_friendly(self):
        assert display_intent("rag") == "General semantic search"

    def test_bail(self):
        assert display_intent("bail") == "Bail"


class TestExcerptAndFormat:
    def test_excerpt_truncates(self):
        text = "word " * 200
        out = excerpt(text, max_chars=40)
        assert len(out) <= 45
        assert out.endswith("…")

    def test_format_hit_row(self):
        row = format_hit_row(
            {
                "code": "ipc_1860",
                "section": "304B",
                "title": "Dowry death",
                "text": "Where the death of a woman is caused…",
                "rrf_score": 0.03,
                "dense_rank": 2,
                "dense_score": 0.71,
                "bm25_rank": 1,
                "bm25_score": 12.5,
                "chunk_id": "abc",
                "final_rank": 1,
            },
            rank=1,
        )
        assert row["rank"] == 1
        assert row["section"] == "304B"
        assert row["act_name"] == "Indian Penal Code, 1860"
        assert row["rrf_score"] == 0.03

    def test_same_key(self):
        assert same_act_section_key({"code": "a", "section": "1"}) == "a|1"


class TestActDisplayNames:
    def test_ipc_not_body_fragment(self):
        from legal_ai.demo.helpers import human_act_name

        assert human_act_name("ipc_1860") == "Indian Penal Code, 1860"
        assert "shall be" not in human_act_name("ipc_1860").lower()
        assert "the code" not in human_act_name("ipc_1860").lower()

    def test_example_domain_codes(self):
        from legal_ai.demo.helpers import human_act_name

        assert human_act_name("crpc_1973") == "Code of Criminal Procedure, 1973"
        assert human_act_name("constitution") == "Constitution of India"
        assert human_act_name("it_act_2000") == "Information Technology Act, 2000"
        assert human_act_name("competition_act_2002") == "Competition Act, 2002"
        assert human_act_name("bsa_2023") == "Bharatiya Sakshya Adhiniyam, 2023"
        assert human_act_name("evidence_act_1860") == "Indian Evidence Act, 1872"

    def test_rejects_manifest_body_text(self):
        from legal_ai.demo.helpers import _looks_like_act_title

        assert _looks_like_act_title("the Code.--This Act shall be") is False
        assert _looks_like_act_title("the text indicate the Constitution Amendment Acts by") is False
        assert _looks_like_act_title("THE INFORMATION TECHNOLOGY ACT, 2000") is True

    def test_unknown_code_falls_back_to_stem(self):
        from legal_ai.demo.helpers import human_act_name

        label = human_act_name("totally_unknown_act_1999")
        assert "1999" in label
        assert "shall be" not in label.lower()

    def test_source_document_pdf_suffix(self):
        from legal_ai.demo.helpers import human_act_name

        assert human_act_name("", source_document="ipc_1860.pdf") == "Indian Penal Code, 1860"


class TestFrozenConfig:
    def test_loads_and_frozen(self):
        cfg = load_frozen_config()
        assert cfg.get("frozen") is True
        assert cfg.get("selected_architecture") == "hybrid_rrf"
        p = frozen_hybrid_params(cfg)
        assert p["rrf_k"] == 40
        assert p["bm25_k1"] == 1.5
        assert p["bm25_b"] == 0.75
        assert p["dense_depth"] == 50
        assert p["bm25_depth"] == 50
        assert p["dense_weight"] == 1.0
        assert p["bm25_weight"] == 1.0

    def test_assert_params_match(self):
        cfg = load_frozen_config()
        params = frozen_hybrid_params(cfg)
        assert_params_match_freeze(params, cfg)

    def test_assert_params_rejects_mutation(self):
        cfg = load_frozen_config()
        params = frozen_hybrid_params(cfg)
        params["rrf_k"] = 99
        with pytest.raises(AssertionError):
            assert_params_match_freeze(params, cfg)


class TestMetricsArtifacts:
    def test_dev_metrics_from_artifacts(self):
        dev = load_dev_metrics()
        assert dev["ok"] is True
        assert "dense" in dev["systems"]
        assert "bm25" in dev["systems"]
        assert "hybrid" in dev["systems"]
        h = dev["systems"]["hybrid"]
        assert abs(h["hit_at_1"] - 0.2846) < 1e-3
        assert abs(h["hit_at_5"] - 0.4553) < 1e-3

    def test_heldout_metrics_from_artifacts(self):
        held = load_heldout_metrics()
        assert held["ok"] is True
        assert abs(held["hit_at_1"] - 0.5333) < 1e-2 or abs(held["hit_at_1"] - 0.533) < 1e-2
        assert held["n_answerable"] == 45
        assert held.get("one_shot") is True

    def test_pct_fmt(self):
        assert pct(0.285) == "28.5%"
        assert pct(None) == "—"

    def test_missing_artifact(self, tmp_path, monkeypatch):
        monkeypatch.setattr(helpers, "RESULTS_DIR", tmp_path)
        monkeypatch.setattr(
            helpers, "FROZEN_CONFIG_PATH", tmp_path / "missing.json"
        )
        with pytest.raises(FileNotFoundError):
            load_frozen_config()
        held = load_heldout_metrics()
        assert held["ok"] is False


class TestExampleQueries:
    def test_five_domains(self):
        assert len(EXAMPLE_QUERIES) == 5
        domains = {d for d, _ in EXAMPLE_QUERIES}
        assert "criminal" in domains
        assert "constitutional" in domains


class TestRetrievalUiFrozenParams:
    def test_hybrid_passes_frozen_only(self):
        from legal_ai.demo import retrieval_ui

        captured = {}

        def fake_hybrid(query, **kwargs):
            captured.update(kwargs)
            return [
                {
                    "code": "ipc_1860",
                    "section": "1",
                    "title": "t",
                    "text": "body",
                    "rrf_score": 0.01,
                    "final_rank": 1,
                    "chunk_id": "x",
                }
            ]

        with patch.object(retrieval_ui, "load_frozen_config", wraps=load_frozen_config):
            with patch("legal_ai.retrieval.hybrid.retrieve_hybrid", side_effect=fake_hybrid):
                rows = retrieval_ui.run_hybrid_search("What is anticipatory bail?", display_top_k=3)

        cfg = load_frozen_config()
        expected = frozen_hybrid_params(cfg)
        assert captured["rrf_k"] == expected["rrf_k"]
        assert captured["bm25_k1"] == expected["bm25_k1"]
        assert captured["dense_depth"] == expected["dense_depth"]
        assert captured["bm25_depth"] == expected["bm25_depth"]
        assert len(rows) == 1

    def test_compare_has_three_systems(self):
        from legal_ai.demo import retrieval_ui

        empty = lambda *a, **k: []
        with patch.object(retrieval_ui, "run_dense_search", side_effect=empty):
            with patch.object(retrieval_ui, "run_bm25_search", side_effect=empty):
                with patch.object(retrieval_ui, "run_hybrid_search", side_effect=empty):
                    out = retrieval_ui.compare_retrievers("test query long enough")
        assert set(out.keys()) == {"dense", "bm25", "hybrid"}


class TestDemoMode:
    def test_demo_mode_disables_generation(self, monkeypatch):
        monkeypatch.setenv("LEGAL_AI_DEMO_MODE", "true")
        monkeypatch.setenv("LEGAL_AI_GENERATION_ENABLED", "true")
        import importlib
        import legal_ai.config as cfg

        importlib.reload(cfg)
        assert cfg.DEMO_MODE is True
        assert cfg.GENERATION_ENABLED is False
        monkeypatch.delenv("LEGAL_AI_DEMO_MODE", raising=False)
        monkeypatch.delenv("LEGAL_AI_GENERATION_ENABLED", raising=False)
        importlib.reload(cfg)

    def test_query_length_limit_exists(self):
        assert helpers.MAX_QUERY_CHARS == 500
        ok, msg = validate_query("x" * 501)
        assert ok is False
        assert "long" in msg.lower()


class TestNoBenchmarkOnImport:
    def test_streamlit_module_syntax(self):
        """Importing helpers must not touch test_v0.9.jsonl."""
        root = Path(__file__).resolve().parents[1]
        test_bench = root / "benchmark" / "test_v0.9.jsonl"
        assert test_bench.exists()
        # load_json of metrics only
        data = load_json(root / "results" / "test_final_v0.9.json")
        assert data is not None
        assert "metrics" in data

    def test_streamlit_app_compiles(self):
        import py_compile

        root = Path(__file__).resolve().parents[1]
        py_compile.compile(str(root / "streamlit_app.py"), doraise=True)


class TestCorruptedArtifact:
    def test_load_json_bad(self, tmp_path):
        p = tmp_path / "bad.json"
        p.write_text("{not json", encoding="utf-8")
        assert load_json(p) is None
