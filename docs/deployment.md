# Deployment — India Legal AI public demo

## Recommended platform

**Streamlit Community Cloud** (or Hugging Face Spaces with a Streamlit entrypoint).

Single command entrypoint:

```bash
streamlit run streamlit_app.py
```

Set:

```bash
LEGAL_AI_DEMO_MODE=true
LEGAL_AI_GENERATION_ENABLED=false
```

## Corpus / index strategy (important)

Raw PDFs and the local ChromaDB directory are **intentionally not committed**.

### Chosen approach for a credible public story

**A — Build-from-local-corpus at setup time (full demo)**  
Developers who hold their own copies of the central-law PDFs:

```bash
pip install -e ".[demo]"
# place PDFs under data/raw/central/
python -c "from legal_ai.ingestion.indexer import build_vectorstore; build_vectorstore()"
streamlit run streamlit_app.py
```

This preserves the Phase 5 engineering story (14,146 indexed provisions, frozen Hybrid RRF) without redistributing PDFs in git.

### Offline sample (no corpus)

```bash
legal-ai demo
```

Uses committed fixtures only — useful for import smoke tests, **not** the full interactive corpus demo.

### Public hosting blocker

Publishing a full live demo requires either:

1. verified redistribution rights for the PDF corpus / a derived index, or
2. hosting the index as a separately licensed artifact with an explicit download step.

**This repository does not claim those redistribution rights.**  
Until that is resolved, the app is **deployment-ready in code**, but a public Live Demo URL should remain a placeholder rather than shipping unlicensed PDFs or Chroma dumps.

Do **not** commit `data/raw/**` or `data/vectorstore/**` to unlock hosting.

## Health checks

- Streamlit loads Evaluation artifacts from `results/*.json` without running benchmarks.
- Search requires a built vectorstore; otherwise a clear error is shown (no stack traces).
- FastAPI remains available via `legal-ai serve` / `uvicorn legal_ai.api.app:app`.

## Environment variables

| Variable | Public demo default |
|----------|---------------------|
| `LEGAL_AI_DEMO_MODE` | `true` |
| `LEGAL_AI_GENERATION_ENABLED` | `false` |
| `LEGAL_AI_VECTOR_DIR` | `data/vectorstore/central` |
| `LEGAL_AI_CORPUS_DIR` | `data/raw/central` |
| `LEGAL_AI_EMBEDDING_MODEL` | `all-MiniLM-L6-v2` |

No `.env` secrets are required for retrieval-only demo mode.
