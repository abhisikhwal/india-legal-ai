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


# Deterministic display names for codes where manifest act_name is missing or
# contaminated by PDF body text. Keys are lowercase filename stems / act codes.
# Only include titles we can state confidently; others use validated manifest
# or filename-stem fallback (never section body text).
CANONICAL_ACT_DISPLAY: dict[str, str] = {
    "ipc_1860": "Indian Penal Code, 1860",
    "crpc_1973": "Code of Criminal Procedure, 1973",
    "cpc_1908": "Code of Civil Procedure, 1908",
    "constitution": "Constitution of India",
    "bns_2023": "Bharatiya Nyaya Sanhita, 2023",
    "bnss_2023": "Bharatiya Nagarik Suraksha Sanhita, 2023",
    "bsa_2023": "Bharatiya Sakshya Adhiniyam, 2023",
    "evidence_act_1860": "Indian Evidence Act, 1872",
    "it_act_2000": "Information Technology Act, 2000",
    "competition_act_2002": "Competition Act, 2002",
    "aadhar_act_2016": "Aadhaar Act, 2016",
    "epf_act_1952": "Employees' Provident Funds and Miscellaneous Provisions Act, 1952",
    "forest_rights_act_2006": "Forest Rights Act, 2006",
    "geo_indi_act_1999": "Geographical Indications of Goods Act, 1999",
    "insolvency_bankruptcy_2016": "Insolvency and Bankruptcy Code, 2016",
    "land_acquis_act_2013": "Land Acquisition Act, 2013",
    "sexual_har_workplace_2013": "Sexual Harassment of Women at Workplace Act, 2013",
    "tobacco_act_2003": "Cigarettes and Other Tobacco Products Act, 2003",
    "blackmarket_commo_1980": "Essential Commodities (Special Provisions) Act, 1981",
    "fishing_foreign_act_1981": "Maritime Zones of India (Regulation of Fishing by Foreign Vessels) Act, 1981",
    "mines_minerals_2015": "Mines and Minerals (Development and Regulation) Amendment Act, 2015",
}

_ACRONYM_TOKENS = {
    "ipc", "crpc", "cpc", "bns", "bnss", "bsa", "it", "gst", "rti", "ndps",
    "epf", "fema", "ibc", "cbi", "nclt", "pocso",
}


def _normalize_act_code(code: str) -> str:
    c = (code or "").strip().lower().replace("\\", "/")
    if "/" in c:
        c = c.rsplit("/", 1)[-1]
    if c.endswith(".pdf"):
        c = c[:-4]
    return c


def _looks_like_act_title(name: str) -> bool:
    """Reject manifest act_name values that are clearly PDF body fragments."""
    n = (name or "").strip()
    if len(n) < 8 or len(n) > 180:
        return False
    if "--" in n:
        return False
    lower = n.lower()
    bad_markers = (
        "shall be",
        "received the assent",
        "indicate the constitution",
        "for the purposes of this",
        "the purposes of this",
        "construed as a reference",
        "paragraphs are based",
        "the following act of parliament",
        "the code.--",
        "the text indicate",
    )
    if any(m in lower for m in bad_markers):
        return False
    if not re.search(
        r"\b(Act|Code|Constitution|Sanhita|Adhiniyam|Rules|Ordinance|Amendment)\b",
        n,
        re.I,
    ):
        return False
    if n.count(" ") > 18:
        return False
    return True


def _prettify_manifest_title(name: str) -> str:
    n = re.sub(r"\s+", " ", (name or "").strip())
    if n.upper().startswith("THE "):
        n = n[4:].strip()
    return n


def format_act_code_fallback(code: str) -> str:
    """Human-readable fallback from act_code / filename stem (never body text)."""
    key = _normalize_act_code(code)
    if not key:
        return "Unknown Act"
    parts = [p for p in key.split("_") if p]
    pretty: list[str] = []
    year: str | None = None
    for p in parts:
        if p.isdigit() and len(p) == 4:
            year = p
            continue
        if p in _ACRONYM_TOKENS:
            pretty.append(p.upper())
        else:
            pretty.append(p.replace("-", " ").title())
    label = " ".join(pretty) if pretty else key
    if year:
        label = f"{label}, {year}"
    return label


@lru_cache(maxsize=1)
def load_act_name_map() -> dict[str, str]:
    """
    Map act_code / filename stem → human-readable Act title.

    Order of preference (applied in human_act_name):
      1. CANONICAL_ACT_DISPLAY
      2. Validated manifest act_name (rejects body-text contamination)
      3. Filename-stem fallback
    """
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
            stem = _normalize_act_code(filename)
            if act_name and _looks_like_act_title(act_name):
                mapping[stem] = _prettify_manifest_title(act_name)
    return mapping


def human_act_name(code: str, source_document: str | None = None) -> str:
    """
    Resolve a display Act name from act_code / source filename.

    Never derives the label from statutory section body text.
    """
    key = _normalize_act_code(code) or _normalize_act_code(source_document or "")
    if not key:
        return "Unknown Act"
    if key in CANONICAL_ACT_DISPLAY:
        return CANONICAL_ACT_DISPLAY[key]
    names = load_act_name_map()
    if key in names and names[key]:
        return names[key]
    return format_act_code_fallback(key)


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
    code = str(hit.get("code", ""))
    source_doc = hit.get("source_document") or hit.get("source_file") or hit.get("filename")
    return {
        "rank": final_rank,
        "code": code,
        "act_name": human_act_name(code, source_document=str(source_doc) if source_doc else None),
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
