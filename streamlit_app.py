"""
India Legal AI — public interactive demo.

Run:
    streamlit run streamlit_app.py

Uses the frozen Hybrid RRF configuration from
results/final_retrieval_config_v0.9.json. Does not retune retrieval,
does not run the held-out benchmark, and does not require an LLM.
"""
from __future__ import annotations

import html
import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

st.set_page_config(
    page_title="India Legal AI",
    page_icon=None,
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ─── Lightweight CSS ─────────────────────────────────────────────────────────
st.markdown(
    """
<style>
  .block-container { padding-top: 1.4rem; padding-bottom: 2rem; max-width: 1100px; }
  .ila-kicker { letter-spacing: 0.08em; text-transform: uppercase; font-size: 0.75rem;
                color: #5b6472; font-weight: 600; margin-bottom: 0.2rem; }
  .ila-title { font-size: 2.1rem; font-weight: 700; line-height: 1.15; margin: 0 0 0.35rem 0;
               color: #111827; }
  .ila-sub { color: #374151; font-size: 1.05rem; margin-bottom: 0.75rem; }
  .ila-disclaimer { background: #f8fafc; border: 1px solid #e5e7eb; border-radius: 8px;
                    padding: 0.65rem 0.9rem; color: #4b5563; font-size: 0.92rem; }
  .ila-primary { border: 1px solid #d1d5db; border-left: 4px solid #1f4b7a;
                 border-radius: 10px; padding: 1rem 1.1rem; background: #ffffff;
                 margin: 0.75rem 0 1rem 0; }
  .ila-card { border: 1px solid #e5e7eb; border-radius: 10px; padding: 0.85rem 1rem;
              background: #fff; margin-bottom: 0.65rem; }
  .ila-act { font-size: 0.85rem; color: #1f4b7a; font-weight: 600; margin-bottom: 0.15rem; }
  .ila-sec { font-size: 1.15rem; font-weight: 700; color: #111827; margin: 0; }
  .ila-title-line { color: #374151; margin: 0.15rem 0 0.55rem 0; }
  .ila-excerpt { font-family: ui-serif, Georgia, Cambria, "Times New Roman", Times, serif;
                 color: #1f2937; background: #f9fafb; border-radius: 6px; padding: 0.7rem 0.8rem;
                 border: 1px solid #eef2f7; line-height: 1.45; }
  .ila-meta { color: #6b7280; font-size: 0.85rem; margin-top: 0.45rem; }
  .ila-intent { display: inline-block; background: #eef2ff; color: #3730a3;
                border-radius: 999px; padding: 0.15rem 0.65rem; font-size: 0.8rem;
                font-weight: 600; }
  .ila-section-label { font-size: 0.8rem; font-weight: 700; letter-spacing: 0.04em;
                       text-transform: uppercase; color: #6b7280; margin: 1.2rem 0 0.4rem; }
</style>
""",
    unsafe_allow_html=True,
)


@st.cache_resource(show_spinner=False)
def _warmup_resources():
    """Load frozen config + warm dense/BM25 backends once."""
    import logging

    from legal_ai.config import DEMO_MODE
    from legal_ai.demo.helpers import load_frozen_config, frozen_hybrid_params

    log = logging.getLogger("legal_ai.demo")
    cfg = load_frozen_config()
    params = frozen_hybrid_params(cfg)
    status = {"config_ok": True, "index_ok": False, "error": None, "params": params}
    try:
        from legal_ai.retrieval.engine import _get_embedder, _get_vectorstore
        from legal_ai.retrieval.bm25 import get_bm25_index

        _get_embedder()
        vs = _get_vectorstore()
        get_bm25_index(k1=params["bm25_k1"], b=params["bm25_b"])
        status["index_ok"] = True
        status["n_vectors"] = vs.count()
    except Exception:
        # Log server-side only — never surface paths/tracebacks to the browser
        log.exception("retrieval index warmup failed")
        if DEMO_MODE:
            status["error"] = (
                "Search is temporarily unavailable. "
                "Please try again later."
            )
        else:
            status["error"] = (
                "Retrieval index is unavailable in this environment. "
                "Build or sync the local vectorstore, then restart the app."
            )
    return status


@st.cache_data(show_spinner=False)
def _cached_dev_metrics():
    from legal_ai.demo.helpers import load_dev_metrics
    return load_dev_metrics()


@st.cache_data(show_spinner=False)
def _cached_heldout_metrics():
    from legal_ai.demo.helpers import load_heldout_metrics
    return load_heldout_metrics()


@st.cache_data(show_spinner=False)
def _cached_frozen_config():
    from legal_ai.demo.helpers import load_frozen_config
    return load_frozen_config()


def _header():
    st.markdown('<div class="ila-kicker">India Legal AI</div>', unsafe_allow_html=True)
    st.markdown(
        '<p class="ila-title">Evidence-first retrieval over Indian statutory law</p>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<p class="ila-sub">Hybrid dense + BM25 search with Reciprocal Rank Fusion '
        "to locate relevant Acts and sections — inspectable ranking, not a chatbot.</p>",
        unsafe_allow_html=True,
    )
    st.markdown(
        '<div class="ila-disclaimer"><strong>Research/demo system. Not legal advice.</strong> '
        "Retrieved excerpts are statutory text from a curated central-law corpus; "
        "they may be incomplete or incorrect for a given question.</div>",
        unsafe_allow_html=True,
    )


def _render_result_card(row: dict, *, primary: bool = False, show_diagnostics: bool = True,
                        intent_label: str | None = None):
    wrap = "ila-primary" if primary else "ila-card"
    rank = row.get("rank") or "—"
    act = html.escape(str(row.get("act_name", "")))
    section = html.escape(str(row.get("section", "")))
    title = html.escape(str(row.get("title", "")))
    excerpt = html.escape(str(row.get("excerpt", "")))
    full = html.escape(str(row.get("full_text") or row.get("excerpt") or ""))
    st.markdown(
        f"""
<div class="{wrap}">
  <div class="ila-act">{act}</div>
  <p class="ila-sec">Section {section}</p>
  <p class="ila-title-line">{title}</p>
  <div class="ila-excerpt">{excerpt}</div>
  <div class="ila-meta">Rank #{html.escape(str(rank))}</div>
</div>
""",
        unsafe_allow_html=True,
    )
    if intent_label and primary:
        st.markdown(
            f'<span class="ila-intent">Detected intent: {html.escape(intent_label)}</span>',
            unsafe_allow_html=True,
        )
        st.caption("Detected intent is a router heuristic — not a ground-truth label.")

    with st.expander("Full statutory text"):
        st.markdown(f'<div class="ila-excerpt">{full}</div>', unsafe_allow_html=True)

    if show_diagnostics:
        with st.expander("Why this result?"):
            st.markdown(
                "The final ranking combines **semantic similarity** from dense retrieval "
                "with **lexical relevance** from BM25 using Reciprocal Rank Fusion. "
                "The RRF score is a rank-fusion signal — **not** a probability or confidence."
            )
            c1, c2, c3 = st.columns(3)
            c1.metric("Final rank", rank)
            c2.metric("RRF score", f"{row.get('rrf_score'):.5f}" if row.get("rrf_score") is not None else "—")
            c3.metric("Section", row.get("section", "—"))
            d1, d2, d3 = st.columns(3)
            d1.write(f"**Dense rank:** {row.get('dense_rank') if row.get('dense_rank') is not None else '—'}")
            d2.write(
                f"**Dense score:** {row.get('dense_score'):.4f}"
                if row.get("dense_score") is not None else "**Dense score:** —"
            )
            d3.write(f"**Act code:** `{row.get('code','')}`")
            b1, b2, b3 = st.columns(3)
            b1.write(f"**BM25 rank:** {row.get('bm25_rank') if row.get('bm25_rank') is not None else '—'}")
            b2.write(
                f"**BM25 score:** {row.get('bm25_score'):.4f}"
                if row.get("bm25_score") is not None else "**BM25 score:** —"
            )
            b3.write(f"**Chunk ID:** `{row.get('chunk_id') or '—'}`")


def page_search(resources: dict):
    from legal_ai.demo.helpers import EXAMPLE_QUERIES, validate_query
    from legal_ai.demo.retrieval_ui import run_hybrid_search, detect_intent_label

    st.markdown('<div class="ila-section-label">Query</div>', unsafe_allow_html=True)

    if "query_text" not in st.session_state:
        st.session_state.query_text = ""

    cols = st.columns(len(EXAMPLE_QUERIES))
    for i, (domain, text) in enumerate(EXAMPLE_QUERIES):
        if cols[i].button(domain, key=f"ex_{i}", use_container_width=True, help=text):
            st.session_state.query_text = text
            st.session_state._run_search = True

    query = st.text_input(
        "Legal question",
        key="query_text",
        placeholder="e.g. What is anticipatory bail?",
        label_visibility="collapsed",
    )
    search_clicked = st.button("Search", type="primary")
    run_search = search_clicked or bool(st.session_state.pop("_run_search", False))

    if not run_search:
        st.info("Enter a question or pick an example domain, then press Search.")
        return

    ok, msg = validate_query(query)
    if not ok:
        st.warning(msg)
        return

    if not resources.get("index_ok"):
        st.error(resources.get("error") or "Index unavailable.")
        return

    try:
        _intent_raw, intent_label = detect_intent_label(query)
        with st.spinner("Running frozen Hybrid RRF…"):
            hits = run_hybrid_search(query, display_top_k=5)
    except Exception:
        st.error("Search failed. The retrieval backend could not complete this query.")
        return

    if not hits:
        st.warning("No statutory provisions retrieved for this query.")
        return

    st.markdown('<div class="ila-section-label">Top match</div>', unsafe_allow_html=True)
    _render_result_card(hits[0], primary=True, intent_label=intent_label)

    if len(hits) > 1:
        st.markdown('<div class="ila-section-label">Alternative matches</div>', unsafe_allow_html=True)
        for row in hits[1:]:
            _render_result_card(row, primary=False)


def page_compare(resources: dict):
    from legal_ai.demo.helpers import validate_query, same_act_section_key
    from legal_ai.demo.retrieval_ui import compare_retrievers

    st.markdown("### Compare Retrievers")
    st.markdown(
        "Same query, three systems from the **frozen** evaluation configuration. "
        "Scores are **not** directly comparable across columns."
    )
    st.caption("Dense = semantic similarity · BM25 = lexical/token overlap · Hybrid = rank fusion of both.")

    q = st.text_input("Query for comparison", placeholder="When is secondary evidence admissible?")
    if not st.button("Compare", type="primary"):
        return
    ok, msg = validate_query(q)
    if not ok:
        st.warning(msg)
        return
    if not resources.get("index_ok"):
        st.error(resources.get("error") or "Index unavailable.")
        return

    try:
        with st.spinner("Running Dense, BM25, and Hybrid…"):
            out = compare_retrievers(q, display_top_k=5)
    except Exception:
        st.error("Comparison failed.")
        return

    # Highlight Act+Section appearing in multiple systems
    keys = {}
    for sys_name, rows in out.items():
        for r in rows:
            k = same_act_section_key(r)
            keys.setdefault(k, set()).add(sys_name)
    overlaps = {k: v for k, v in keys.items() if len(v) >= 2}
    if overlaps:
        st.success(
            "Shared Act+Section across systems: "
            + ", ".join(sorted(f"{k.replace('|', ' §')} ({'/'.join(sorted(v))})" for k, v in overlaps.items())[:5])
        )

    c_dense, c_bm25, c_hyb = st.columns(3)
    panels = [
        (c_dense, "Dense", "dense", "dense_score", "similarity"),
        (c_bm25, "BM25", "bm25", "bm25_score", "BM25 score"),
        (c_hyb, "Hybrid RRF", "hybrid", "rrf_score", "RRF score"),
    ]
    for col, title, key, score_field, score_label in panels:
        with col:
            st.markdown(f"**{title}**")
            rows = out.get(key) or []
            if not rows:
                st.info("No hits.")
                continue
            for r in rows:
                score = r.get(score_field)
                score_txt = f"{score:.4f}" if isinstance(score, (int, float)) else "—"
                st.markdown(
                    f"**#{r.get('rank')}** · {r.get('act_name')}<br/>"
                    f"Section **{r.get('section')}** — {r.get('title')}<br/>"
                    f"<span style='color:#6b7280;font-size:0.85rem'>{score_label}: {score_txt}</span>",
                    unsafe_allow_html=True,
                )
                st.divider()


def page_evaluation():
    from legal_ai.demo.helpers import pct, fmt_mrr, fmt_ms

    st.markdown("### Evaluation")
    st.markdown(
        "Metrics are loaded from committed Phase 5 result artifacts. "
        "Development and held-out numbers are **different evaluation sets** — "
        "not an improvement sequence."
    )

    st.markdown("#### Development-set retrieval comparison")
    st.caption("n = 123 answerable queries · benchmark/dev_v0.9.jsonl")
    dev = _cached_dev_metrics()
    if not dev.get("ok"):
        st.error("Could not load development result artifacts.")
        for e in dev.get("errors") or []:
            st.caption(e)
    else:
        systems = dev["systems"]
        rows = [
            ("Dense", systems.get("dense")),
            ("BM25", systems.get("bm25")),
            ("Hybrid RRF", systems.get("hybrid")),
        ]
        table = []
        for name, s in rows:
            if not s:
                continue
            table.append({
                "Retriever": name,
                "Hit@1": pct(s["hit_at_1"]),
                "Hit@3": pct(s["hit_at_3"]),
                "Hit@5": pct(s["hit_at_5"]),
                "MRR": fmt_mrr(s["mrr"]),
                "warm p50": fmt_ms(s.get("warm_p50")),
            })
        st.dataframe(table, use_container_width=True, hide_index=True)
        st.caption("Latency depends on machine/environment; local evaluation only.")

    st.divider()
    st.markdown("#### Frozen held-out evaluation")
    st.caption(
        "AI-assisted source-evidence reviewed test set · "
        "final config frozen before this one-shot evaluation"
    )
    held = _cached_heldout_metrics()
    if not held.get("ok"):
        st.error(held.get("error") or "Held-out result artifact missing.")
    else:
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Hit@1", pct(held["hit_at_1"]))
        m2.metric("Hit@3", pct(held["hit_at_3"]))
        m3.metric("Hit@5", pct(held["hit_at_5"]))
        m4.metric("MRR", fmt_mrr(held["mrr"]))
        st.markdown(
            f"- Total held-out records: **{held.get('n_total', 50)}**  \n"
            f"- Answerable (scored): **{held.get('n_answerable', 45)}**  \n"
            f"- No-answer challenge (not scored as abstention): **{held.get('n_no_answer', 5)}**  \n"
            f"- Zero dev/test group overlap  \n"
            f"- One-shot after freeze: **{held.get('one_shot', True)}**  \n"
            f"- Local warm p50 ≈ {fmt_ms(held.get('warm_p50'))}"
        )
        st.info(
            "The held-out set underwent AI-assisted source-evidence review against "
            "the supplied statutory excerpts. It has not been independently "
            "validated by a legal expert."
        )
        st.warning(
            "Do not read development Hybrid Hit@1 and held-out Hybrid Hit@1 as an "
            "improvement. They evaluate different query sets."
        )

    with st.expander("Historical pre-cleanup baseline"):
        st.markdown(
            "The Phase 2A 21-query result (Hit@1 47.6% / Hit@3 52.4% / Hit@5 52.4%) "
            "used the **old 69,357-vector corpus** and is **not directly comparable** "
            "with the cleaned 14,146-vector / v0.9 evaluation."
        )


def page_architecture(resources: dict):
    st.markdown("### Architecture")
    st.markdown(
        """
```text
PDF STATUTES
     ↓
CANONICAL SECTION EXTRACTION
     ↓
14,146 INDEXED PROVISIONS
     ↓
     ├───────────────┐
     ↓               ↓
DENSE RETRIEVAL     BM25
MiniLM              Okapi lexical
     ↓               ↓
     └──────┬────────┘
            ↓
       RRF FUSION
         k = 40
            ↓
RANKED ACT + SECTION EVIDENCE
```
"""
    )
    cfg = _cached_frozen_config()
    p = cfg.get("parameters") or {}
    c1, c2, c3 = st.columns(3)
    c1.markdown("**Dense**  \n`all-MiniLM-L6-v2`  \ncosine · depth 50")
    c2.markdown(
        f"**BM25**  \nOkapi  \nk1={p.get('bm25_k1', 1.5)} · b={p.get('bm25_b', 0.75)} · depth 50"
    )
    c3.markdown(f"**Fusion**  \nReciprocal Rank Fusion  \nrrf_k={p.get('rrf_k', 40)} · equal weights")

    st.markdown("#### Stack")
    st.markdown(
        "- **API:** FastAPI  \n"
        "- **Demo:** Streamlit  \n"
        "- **Evaluation:** source-grounded benchmark with exact Act+Section matching  \n"
        "- **Generation:** not required for this demo (evidence-first)"
    )

    st.markdown("#### Corpus")
    st.markdown(
        """
A curated corpus of Indian **central-law** documents (not all Indian law):

| Item | Count |
|------|------:|
| Source PDFs | 133 |
| Text-producing documents | 132 |
| Canonical chunks | 14,147 |
| Indexed non-empty chunks | 14,146 |
| Scanned / no-text | 1 |
"""
    )
    if resources.get("index_ok"):
        st.caption(f"Loaded index vectors in this runtime: {resources.get('n_vectors', '—')}")

    st.markdown("#### Limitations")
    st.markdown(
        "- Research/demo system — **not legal advice**  \n"
        "- Curated corpus — not complete Indian legislation  \n"
        "- Retrieval can return wrong or nearby sections  \n"
        "- Benchmark has AI-assisted source review, not legal-expert validation  \n"
        "- No calibrated abstention for unsupported questions  \n"
        "- Latency depends on the runtime environment"
    )


def main():
    _header()
    resources = _warmup_resources()

    tab_search, tab_compare, tab_eval, tab_arch = st.tabs(
        ["Search", "Compare Retrievers", "Evaluation", "Architecture"]
    )
    with tab_search:
        page_search(resources)
    with tab_compare:
        page_compare(resources)
    with tab_eval:
        page_evaluation()
    with tab_arch:
        page_architecture(resources)

    st.divider()
    st.caption(
        "India Legal AI · frozen Hybrid RRF (Phase 5) · "
        "benchmark v0.9-source-reviewed · research/demo — not legal advice"
    )


if __name__ == "__main__":
    main()
