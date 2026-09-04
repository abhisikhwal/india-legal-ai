"""Public demo helpers — formatting, validation, artifact loading (no retrieval mutation)."""
from __future__ import annotations

import csv
import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

from legal_ai.config import _ROOT

RESULTS_DIR = _ROOT / "results"
MANIFEST_PATH = _ROOT / "data" / "corpus_manifest.csv"
FROZEN_CONFIG_PATH = RESULTS_DIR / "final_retrieval_config_v0.9.json"

# UI example queries (not chosen from held-out tuning)
EXAMPLE_QUERIES: list[tuple[str, str]] = [
    ("criminal", "What is anticipatory bail?"),
    ("constitutional", "What writs can the Supreme Court issue for fundamental rights?"),
    ("information technology", "What law covers publishing obscene material online?"),
    ("corporate", "When can the Competition Commission investigate anti-competitive agreements?"),
    ("civil/procedural", "When is secondary evidence admissible?"),
]

INTENT_DISPLAY: dict[str, str] = {
    "punishment": "Punishment",
    "penalty_min": "Minimum penalty",
    "penalty_max": "Maximum penalty",
    "penalty_range": "Penalty range",
    "definition": "Definition",
    "offence_scope": "Offence scope",
    "statute_text": "Statute text",
    "procedure": "Procedure",
    "bail": "Bail",
    "rag": "General semantic search",
}

MAX_QUERY_CHARS = 500
MIN_QUERY_CHARS = 3


def validate_query(query: str) -> tuple[bool, str]:
    """Return (ok, message). Reject blank/too-short/too-long queries."""
    if query is None:
        return False, "Enter a legal question to search."
    q = query.strip()
    if not q:
        return False, "Enter a legal question to search."
    if len(q) < MIN_QUERY_CHARS:
        return False, "Query is too short. Try a more complete legal question."
    if len(q) > MAX_QUERY_CHARS:
        return False, f"Query is too long (max {MAX_QUERY_CHARS} characters)."
    return True, ""


def display_intent(intent: str | None) -> str:
    if not intent:
        return "Unknown"
    return INTENT_DISPLAY.get(intent, intent.replace("_", " ").title())


def excerpt(text: str, max_chars: int = 420) -> str:
    text = re.sub(r"\s+", " ", (text or "")).strip()
    if len(text) <= max_chars:
        return text
    cut = text[:max_chars].rsplit(" ", 1)[0]
    return cut + "…"


@lru_cache(maxsize=1)
def load_act_name_map() -> dict[str, str]:
    """Map act_code / filename stem → human-readable act title from manifest."""
    mapping: dict[str, str] = {}
    if not MANIFEST_PATH.exists():
        return mapping
    with MANIFEST_PATH.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            filename = (row.get("filename") or "").strip()
            act_name = (row.get("act_name") or "").strip()
            if not filename:
                continue
            stem = Path(filename).stem.lower()
            code = stem
            if act_name:
                mapping[code] = act_name
            else:
                # Readable fallback from stem
                mapping[code] = stem.replace("_", " ").title()
    return mapping


def human_act_name(code: str) -> str:
    code_l = (code or "").strip().lower()
    names = load_act_name_map()
    if code_l in names and names[code_l]:
        return names[code_l]
    return (code or "Unknown Act").replace("_", " ").title()


def load_json(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def load_frozen_config() -> dict[str, Any]:
    cfg = load_json(FROZEN_CONFIG_PATH)
    if not cfg:
        raise FileNotFoundError(
            f"Frozen retrieval config missing: {FROZEN_CONFIG_PATH}"
        )
    if not cfg.get("frozen"):
        raise ValueError("Retrieval config exists but is not marked frozen=true")
    return cfg


def frozen_hybrid_params(cfg: dict[str, Any] | None = None) -> dict[str, Any]:
    """Return immutable Hybrid RRF parameters from the Phase 5 freeze file."""
    cfg = cfg or load_frozen_config()
    p = dict(cfg.get("parameters") or {})
    return {
        "top_k": int(p.get("top_k", 10)),
        "rrf_k": int(p.get("rrf_k", 40)),
        "dense_depth": int(p.get("dense_depth", 50)),
        "bm25_depth": int(p.get("bm25_depth", 50)),
        "dense_weight": float(p.get("dense_weight", 1.0)),
        "bm25_weight": float(p.get("bm25_weight", 1.0)),
        "bm25_k1": float(p.get("bm25_k1", 1.5)),
        "bm25_b": float(p.get("bm25_b", 0.75)),
    }


def assert_params_match_freeze(params: dict[str, Any], cfg: dict[str, Any] | None = None) -> None:
    expected = frozen_hybrid_params(cfg)
    for key, val in expected.items():
        if params.get(key) != val:
            raise AssertionError(
                f"UI/runtime parameter '{key}'={params.get(key)!r} "
                f"does not match frozen config {val!r}"
            )


def format_hit_row(hit: dict[str, Any], rank: int | None = None) -> dict[str, Any]:
    """Normalize a retrieval hit for UI display."""
    final_rank = rank or hit.get("final_rank") or hit.get("dense_rank") or hit.get("bm25_rank")
    return {
        "rank": final_rank,
        "code": hit.get("code", ""),
        "act_name": human_act_name(str(hit.get("code", ""))),
        "section": str(hit.get("section", "")),
        "title": (hit.get("title") or "").strip() or "(untitled)",
        "excerpt": excerpt(str(hit.get("text", ""))),
        "full_text": hit.get("text", ""),
        "source": hit.get("source", ""),
        "score": hit.get("score"),
        "rrf_score": hit.get("rrf_score"),
        "dense_rank": hit.get("dense_rank"),
        "dense_score": hit.get("dense_score"),
        "bm25_rank": hit.get("bm25_rank"),
        "bm25_score": hit.get("bm25_score"),
        "chunk_id": hit.get("chunk_id", ""),
    }


def load_dev_metrics() -> dict[str, Any]:
    """Load DEV comparison metrics from committed result artifacts."""
    out: dict[str, Any] = {"ok": True, "systems": {}, "errors": []}
    mapping = {
        "dense": RESULTS_DIR / "dev_dense_v0.9.json",
        "bm25": RESULTS_DIR / "dev_bm25_v0.9.json",
        "hybrid": RESULTS_DIR / "dev_hybrid_rrf_k40_probe.json",
    }
    for key, path in mapping.items():
        data = load_json(path)
        if not data or "metrics" not in data:
            out["ok"] = False
            out["errors"].append(f"Missing or invalid: {path.name}")
            continue
        m = data["metrics"]
        lat = data.get("latency_ms") or {}
        out["systems"][key] = {
            "hit_at_1": m.get("hit_at_1"),
            "hit_at_3": m.get("hit_at_3"),
            "hit_at_5": m.get("hit_at_5"),
            "mrr": m.get("mrr"),
            "warm_p50": lat.get("warm_p50"),
            "warm_p95": lat.get("warm_p95"),
            "n_answerable": data.get("n_answerable_evaluated"),
            "path": path.name,
        }
    return out


def load_heldout_metrics() -> dict[str, Any]:
    data = load_json(RESULTS_DIR / "test_final_v0.9.json")
    if not data or "metrics" not in data:
        return {"ok": False, "error": "results/test_final_v0.9.json missing or invalid"}
    m = data["metrics"]
    lat = data.get("latency_ms") or {}
    return {
        "ok": True,
        "hit_at_1": m.get("hit_at_1"),
        "hit_at_3": m.get("hit_at_3"),
        "hit_at_5": m.get("hit_at_5"),
        "mrr": m.get("mrr"),
        "warm_p50": lat.get("warm_p50"),
        "warm_p95": lat.get("warm_p95"),
        "n_answerable": data.get("n_answerable_evaluated"),
        "n_no_answer": data.get("n_no_answer_excluded"),
        "n_total": data.get("n_records_total"),
        "one_shot": bool((data.get("config") or {}).get("one_shot")),
    }


def pct(x: float | None) -> str:
    if x is None:
        return "—"
    return f"{100.0 * float(x):.1f}%"


def fmt_mrr(x: float | None) -> str:
    if x is None:
        return "—"
    return f"{float(x):.3f}"


def fmt_ms(x: float | None) -> str:
    if x is None:
        return "—"
    return f"~{float(x):.0f} ms"


def same_act_section_key(hit: dict[str, Any]) -> str:
    return f"{hit.get('code','')}|{hit.get('section','')}"
