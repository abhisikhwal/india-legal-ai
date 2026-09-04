#!/usr/bin/env python3
"""
VPS pre-public validation for India Legal AI.

Does NOT run the held-out benchmark.
Does NOT require an LLM.

Usage (on the server, from the app checkout):

    source /opt/india-legal-ai/venv/bin/activate
    set -a && source /opt/india-legal-ai/env.deploy && set +a
    python deploy/validate_runtime.py
"""
from __future__ import annotations

import sys
import time


def main() -> int:
    errors: list[str] = []

    print("== imports ==")
    try:
        from legal_ai.demo.helpers import (
            frozen_hybrid_params,
            load_dev_metrics,
            load_frozen_config,
            load_heldout_metrics,
        )
        from legal_ai.demo.retrieval_ui import run_hybrid_search
    except Exception as exc:
        print("FAIL: package import:", type(exc).__name__)
        return 1

    print("== frozen config ==")
    try:
        cfg = load_frozen_config()
        params = frozen_hybrid_params(cfg)
        assert cfg.get("frozen") is True
        assert params["rrf_k"] == 40
        assert params["bm25_k1"] == 1.5
        assert params["bm25_b"] == 0.75
        assert params["dense_depth"] == 50
        assert params["bm25_depth"] == 50
        print("OK: Hybrid RRF freeze matched")
    except Exception as exc:
        print("FAIL: frozen config:", type(exc).__name__)
        errors.append("config")

    print("== evaluation artifacts ==")
    try:
        dev = load_dev_metrics()
        held = load_heldout_metrics()
        assert dev.get("ok") and held.get("ok")
        print("OK: DEV + held-out JSON loaded (no benchmark run)")
    except Exception as exc:
        print("FAIL: artifacts:", type(exc).__name__)
        errors.append("artifacts")

    print("== vectorstore + embedder + BM25 ==")
    try:
        from legal_ai.retrieval.bm25 import get_bm25_index
        from legal_ai.retrieval.engine import _get_embedder, _get_vectorstore

        emb = _get_embedder()
        vs = _get_vectorstore()
        n = vs.count()
        idx = get_bm25_index(k1=1.5, b=0.75)
        print(f"OK: vectors={n} bm25_docs={idx.n_docs} model={type(emb).__name__}")
        if n != 14146:
            print(f"FAIL: expected 14146 indexed vectors, got {n}")
            errors.append("vector_count")
        if idx.n_docs != 14146:
            print(f"FAIL: expected BM25 docs=14146, got {idx.n_docs}")
            errors.append("bm25_count")
    except Exception as exc:
        print("FAIL: index warmup:", type(exc).__name__)
        errors.append("index")

    print("== hybrid query ==")
    try:
        t0 = time.perf_counter()
        hits = run_hybrid_search("What is anticipatory bail?", display_top_k=5)
        ms = (time.perf_counter() - t0) * 1000
        if not hits:
            print("FAIL: no hits")
            errors.append("search")
        else:
            top = hits[0]
            print(
                f"OK: {len(hits)} hits in {ms:.0f} ms · "
                f"#{top.get('rank')} {top.get('code')} § {top.get('section')}"
            )
    except Exception as exc:
        print("FAIL: hybrid search:", type(exc).__name__)
        errors.append("search")

    if errors:
        print("RESULT: FAIL", ",".join(errors))
        return 1
    print("RESULT: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
