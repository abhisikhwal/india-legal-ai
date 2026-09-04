"""
India Legal AI — Streamlit Demo
Run with: streamlit run streamlit_app.py
"""

import sys
from pathlib import Path
import streamlit as st
import pandas as pd

# ─── Page config ─────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="India Legal AI",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Ensure project root is importable ───────────────────────────────────────

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# ─── Lazy import RAG backend (safe if vectorstore not built) ─────────────────

@st.cache_resource(show_spinner="Loading RAG pipeline…")
def load_pipeline():
    try:
        from legal_ai.retrieval.engine import answer, retrieve_statutes
        from legal_ai.retrieval.chain import chain_retrieve_legal_info
        from legal_ai.intents.classifier import parse_intent
        return answer, retrieve_statutes, chain_retrieve_legal_info, parse_intent, True
    except Exception as e:
        return None, None, None, None, False

answer_fn, retrieve_fn, chain_fn, intent_fn, pipeline_ok = load_pipeline()

# ─── Sidebar ─────────────────────────────────────────────────────────────────

with st.sidebar:
    st.image("https://upload.wikimedia.org/wikipedia/commons/thumb/4/41/Flag_of_India.svg/320px-Flag_of_India.svg.png", width=80)
    st.title("⚖️ India Legal AI")
    st.markdown("""
A **Retrieval-Augmented Generation** system for Indian legal documents.

**Indexed acts:**
- Bharatiya Nyaya Sanhita 2023 (BNS)
- Indian Penal Code 1860 (IPC)
- Constitution of India
- Code of Civil Procedure 1908
- Code of Criminal Procedure 1973
- Bharatiya Nagarik Suraksha Sanhita 2023
- Bharatiya Sakshya Adhiniyam 2023
- Indian Evidence Act 1860
    """)
    st.divider()
    st.markdown("**Tech stack**")
    st.markdown("""
- Embeddings: `all-MiniLM-L6-v2`
- Vector store: ChromaDB
- API: FastAPI
- Chunking: Section-level (regex)
    """)
    st.divider()
    top_k = st.slider("Results to retrieve (top-k)", 1, 10, 5)
    st.caption("Built by [Abhinav Sikhwal](https://github.com/abhisikhwal)")

# ─── Main area ───────────────────────────────────────────────────────────────

st.title("⚖️ India Legal AI — RAG Query System")
st.markdown("Ask any question about Indian law. The system retrieves relevant statute sections using semantic search.")

if not pipeline_ok:
    st.error(
        "**Vector store not found.** "
        "Run `from legal_ai.ingestion.indexer import build_vectorstore; build_vectorstore()` "
        "from the project root first, then restart this app.  "
        "For an offline demo without the corpus, run `legal-ai demo` from the terminal.",
        icon="🚫"
    )
    st.stop()

# ─── Query examples ──────────────────────────────────────────────────────────

EXAMPLES = [
    "What is the punishment for theft?",
    "Define robbery under IPC",
    "What constitutes defamation?",
    "Minimum penalty for murder",
    "Procedure for filing an FIR",
    "Bail conditions for cognizable offence",
    "Elements of cheating under BNS",
    "Text of section 302 of ipc_1860",
]

st.markdown("**Try an example:**")
cols = st.columns(4)
selected_example = None
for i, ex in enumerate(EXAMPLES):
    if cols[i % 4].button(ex, key=f"ex_{i}", use_container_width=True):
        selected_example = ex

# ─── Query input ─────────────────────────────────────────────────────────────

query = st.text_input(
    "Enter your legal question",
    value=selected_example or "",
    placeholder="e.g. What is the punishment for theft under IPC?",
)

tab_quick, tab_chain = st.tabs(["Quick Answer", "Deep Dive (Chain Retrieval)"])

# ─── Helper: render result cards ─────────────────────────────────────────────

def render_results(df: pd.DataFrame, label: str = ""):
    if df is None or df.empty:
        st.info(f"No results found for: {label}")
        return
    for _, row in df.iterrows():
        score_str = f"  —  similarity {row['score']:.3f}" if row.get("score") else ""
        source_badge = "🔵 semantic" if row.get("source") == "semantic" else "🟡 keyword"
        with st.expander(
            f"**{row.get('code','').upper()} § {row.get('section','')}** — {row.get('title','')}{score_str}  {source_badge}",
            expanded=False
        ):
            st.markdown(row.get("text", ""))

# ─── Tab 1: Quick Answer ─────────────────────────────────────────────────────

with tab_quick:
    if query:
        intent, topic = intent_fn(query)

        col_a, col_b = st.columns([1, 2])
        with col_a:
            st.metric("Detected Intent", intent.replace("_", " ").title())
        with col_b:
            if topic:
                st.metric("Extracted Topic", topic)

        with st.spinner("Searching…"):
            results_df = answer_fn(query)

        st.markdown(f"**{len(results_df) if results_df is not None else 0} section(s) retrieved**")
        render_results(results_df, query)
    else:
        st.markdown("*Enter a question above to get started.*")

# ─── Tab 2: Chain Retrieval ──────────────────────────────────────────────────

with tab_chain:
    st.markdown("""
**Four-stage retrieval chain** runs four independently augmented sub-queries:
1. **Definition** — what does this term mean in law?
2. **Punishment** — what are the penalties?
3. **Procedure** — how is this investigated / tried?
4. **Safeguards** — what are the exceptions or defences?
""")
    if query:
        with st.spinner("Running chain retrieval…"):
            chain_result = chain_fn(query, top_k=top_k)

        for category, rows in chain_result.items():
            st.subheader(f"{'📖' if category=='definition' else '⚖️' if category=='punishment' else '📋' if category=='procedure' else '🛡️'} {category.title()}")
            if rows:
                render_results(pd.DataFrame(rows))
            else:
                st.info(f"No results found for {category}.")
            st.divider()
    else:
        st.markdown("*Enter a question above to run chain retrieval.*")

# ─── Footer ──────────────────────────────────────────────────────────────────

st.divider()
st.caption(
    "India Legal AI · Sentence-BERT embeddings · ChromaDB vector search · "
    "[GitHub](https://github.com/abhisikhwal/india-legal-ai)"
)
