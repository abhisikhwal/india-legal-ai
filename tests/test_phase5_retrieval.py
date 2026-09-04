"""
Phase 5 unit tests: BM25, RRF, evaluation runner serialization, config freeze.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from legal_ai.retrieval.bm25 import BM25Index, tokenize
from legal_ai.retrieval.hybrid import reciprocal_rank_fusion
from legal_ai.evaluation.metrics import compute_hit_at_k, _exact_target_match
from legal_ai.evaluation.runner import results_to_metric_format, save_result

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
CONFIG = RESULTS / "final_retrieval_config_v0.9.json"


class TestBM25:
    def _index(self) -> BM25Index:
        chunks = [
            {
                "id": "1", "code": "ipc_1860", "section": "302",
                "title": "Punishment for murder",
                "text": "Whoever commits murder shall be punished with death or imprisonment for life.",
            },
            {
                "id": "2", "code": "ipc_1860", "section": "379",
                "title": "Punishment for theft",
                "text": "Whoever commits theft shall be punished with imprisonment of either description.",
            },
            {
                "id": "3", "code": "crpc_1973", "section": "154",
                "title": "Information in cognizable cases",
                "text": "Every information relating to the commission of a cognizable offence.",
            },
        ]
        return BM25Index.build(chunks)

    def test_tokenize_deterministic(self):
        assert tokenize("Hello, IPC-302!") == ["hello", "ipc", "302"]

    def test_murder_ranks_above_theft(self):
        hits = self._index().score_query("punishment for murder", top_k=3)
        assert hits[0]["section"] == "302"
        assert hits[0]["bm25_rank"] == 1
        assert hits[0]["chunk_id"] == "1"
        assert hits[0]["bm25_score"] > 0

    def test_empty_query(self):
        assert self._index().score_query("", top_k=5) == []


class TestRRF:
    def test_rrf_basic_fusion(self):
        dense = [
            {"chunk_id": "a", "code": "x", "section": "1", "source": "dense", "score": 0.9},
            {"chunk_id": "b", "code": "x", "section": "2", "source": "dense", "score": 0.8},
        ]
        bm25 = [
            {"chunk_id": "b", "code": "x", "section": "2", "source": "bm25", "bm25_rank": 1, "bm25_score": 5},
            {"chunk_id": "a", "code": "x", "section": "1", "source": "bm25", "bm25_rank": 2, "bm25_score": 4},
        ]
        fused = reciprocal_rank_fusion([dense, bm25], k=60, top_k=2)
        assert len(fused) == 2
        assert fused[0]["final_rank"] == 1
        assert "rrf_score" in fused[0]
        # both appear in both lists → equal RRF; tie-break by chunk_id
        assert {f["chunk_id"] for f in fused} == {"a", "b"}

    def test_duplicate_candidate_merging(self):
        dense = [{"chunk_id": "z", "code": "a", "section": "1", "source": "dense", "text": "hello"}]
        bm25 = [{"chunk_id": "z", "code": "a", "section": "1", "source": "bm25", "bm25_score": 3.0}]
        fused = reciprocal_rank_fusion([dense, bm25], k=60, top_k=5)
        assert len(fused) == 1
        assert fused[0]["dense_rank"] == 1
        assert fused[0]["bm25_rank"] == 1
        assert fused[0]["text"] == "hello"

    def test_rrf_formula(self):
        # Single list: score = 1/(k+rank)
        ranking = [{"chunk_id": "only", "code": "a", "section": "1", "source": "dense"}]
        fused = reciprocal_rank_fusion([ranking], k=60, top_k=1)
        assert fused[0]["rrf_score"] == pytest.approx(1.0 / 61.0)


class TestExactActSectionEval:
    def test_ipc_not_bns(self):
        assert not _exact_target_match(
            {"code": "ipc_1860", "section": "302"},
            {"act": "bns_2023", "section": "302"},
        )

    def test_hit_at_k_uses_act_section(self):
        results = [[
            {"metadata": {"code": "ipc_1860", "section": "302"}},
            {"metadata": {"code": "bns_2023", "section": "302"}},
        ]]
        targets = [[{"act": "bns_2023", "section": "302"}]]
        assert compute_hit_at_k(results, targets, 1) == 0.0
        assert compute_hit_at_k(results, targets, 2) == 1.0


class TestEvalSerialization:
    def test_results_to_metric_format(self):
        hits = [{"code": "ipc_1860", "section": "302", "score": 0.5, "chunk_id": "abc"}]
        out = results_to_metric_format(hits)
        assert out[0]["metadata"]["code"] == "ipc_1860"
        assert out[0]["metadata"]["section"] == "302"

    def test_save_result_roundtrip(self, tmp_path: Path):
        payload = {"metrics": {"hit_at_1": 0.5}, "system": "test"}
        path = tmp_path / "out.json"
        save_result(path, payload)
        loaded = json.loads(path.read_text(encoding="utf-8"))
        assert loaded["metrics"]["hit_at_1"] == 0.5


class TestConfigFreeze:
    def test_frozen_config_exists_and_valid(self):
        assert CONFIG.exists(), "final_retrieval_config_v0.9.json missing"
        cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
        assert cfg["frozen"] is True
        assert cfg["benchmark_version"] == "v0.9-source-reviewed"
        assert cfg["selected_architecture"] == "hybrid_rrf"
        assert cfg["corpus_content_sha256"].startswith("8c2e18c9")
        assert cfg["parameters"]["rrf_k"] == 40
        assert cfg["reranker"]["used"] is False

    def test_bm25_determinism(self):
        chunks = [
            {"id": "1", "code": "a", "section": "1", "title": "T", "text": "alpha beta gamma"},
            {"id": "2", "code": "a", "section": "2", "title": "U", "text": "beta delta"},
        ]
        a = BM25Index.build(chunks).score_query("alpha beta", top_k=2)
        b = BM25Index.build(chunks).score_query("alpha beta", top_k=2)
        assert [x["chunk_id"] for x in a] == [x["chunk_id"] for x in b]
        assert [x["bm25_score"] for x in a] == [x["bm25_score"] for x in b]
