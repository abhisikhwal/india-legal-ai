# India Legal AI

**Evidence-first retrieval over Indian statutory law.**

Hybrid dense + BM25 search with Reciprocal Rank Fusion to locate relevant Acts and sections — inspectable ranking diagnostics, not a chatbot.

[![Live Demo](https://img.shields.io/badge/Live%20Demo-placeholder-lightgrey)](#interactive-demo)
[![Evaluation](https://img.shields.io/badge/Evaluation-v0.9%20source--reviewed-0B5FFF)](#evaluation)
[![Architecture](https://img.shields.io/badge/Architecture-Hybrid%20RRF-1f4b7a)](#architecture)
[![Run Locally](https://img.shields.io/badge/Run%20Locally-Streamlit-FF4B4B)](#interactive-demo)

> **Research/demo system. Not legal advice.**
> Curated Indian **central-law** corpus — not all Indian legislation.

<!-- Screenshot / GIF: see docs/demo_capture_guide.md
![Demo](docs/assets/demo_walkthrough.gif)
-->

---

## What it does

Ask a plain-English legal question → Hybrid RRF retrieval → ranked **Act + Section** statutory evidence → inspect **Why this result?** diagnostics (dense / BM25 / RRF ranks).

The product interaction is retrieval and ranking provenance, not free-form legal advice generation.

---

## Key technical highlights

- Hybrid dense (`all-MiniLM-L6-v2`) + Okapi BM25 statutory retrieval with Reciprocal Rank Fusion (`rrf_k=40`)
- Deterministic corpus extraction / provenance over **14,146** indexed provisions
- Exact Act+Section benchmark scoring with a leakage-safe grouped development/test split
- AI-assisted source-evidence reviewed held-out set (`v0.9-source-reviewed`) — **not** legal-expert validated
- FastAPI package + Streamlit demo with inspectable ranking diagnostics and Dense vs BM25 vs Hybrid comparison

---

## Frozen held-out result

Configuration frozen in `results/final_retrieval_config_v0.9.json` **before** one-shot test evaluation. **No post-test tuning.**

| Metric | Value |
|--------|------:|
| Hit@1 | **53.3%** |
| Hit@3 | **71.1%** |
| Hit@5 | **71.1%** |
| MRR | **0.622** |

n = **45** answerable queries (50 total held-out records; 5 no-answer challenge queries excluded from abstention scoring).
Local evaluation warm p50 ≈ **25 ms** (environment-dependent).

The held-out set underwent **AI-assisted source-evidence review** against supplied statutory excerpts. It has **not** been independently validated by a legal expert.

---

## Development-set retrieval comparison

Development set, **n = 123** answerable queries (`benchmark/dev_v0.9.jsonl`).

| Retriever | Hit@1 | Hit@3 | Hit@5 | MRR |
|-----------|------:|------:|------:|----:|
| Dense | 26.8% | 38.2% | 44.7% | 0.339 |
| BM25 | 22.8% | 35.0% | 40.6% | 0.310 |
| Hybrid RRF | 28.5% | 39.8% | 45.5% | 0.363 |

DEV and held-out numbers are **different evaluation sets**. Do **not** interpret 28.5% → 53.3% as an improvement.

---

## Architecture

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
       RRF FUSION  (k = 40)
            ↓
RANKED ACT + SECTION EVIDENCE
```

| Component | Detail |
|-----------|--------|
| Dense | `all-MiniLM-L6-v2`, cosine, candidate depth 50 |
| Lexical | Okapi BM25 (`k1=1.5`, `b=0.75`), depth 50 |
| Fusion | Reciprocal Rank Fusion, equal weights |
| API | FastAPI (`legal_ai.api.app`) |
| Demo | Streamlit (`streamlit_app.py`) |
| Evaluation | Source-grounded benchmark, exact Act+Section match |

### Corpus

| Item | Count |
|------|------:|
| Source PDFs | 133 |
| Text-producing documents | 132 |
| Canonical chunks | 14,147 |
| Indexed non-empty chunks | 14,146 |
| Scanned / no-text | 1 |

`corpus_content_sha256`: `8c2e18c9c9848271f952a55e891157013aef3f1481a8410e860b6a17ce88c590`

Raw PDFs and local ChromaDB are **not** committed. Rebuild locally from your own document copies — see [docs/deployment.md](docs/deployment.md).

---

## Interactive demo

```bash
pip install -e ".[demo]"
# Full corpus: sync or build the Chroma index under data/vectorstore/central/
set LEGAL_AI_DEMO_MODE=true          # Windows
# export LEGAL_AI_DEMO_MODE=true     # Unix
streamlit run streamlit_app.py
```

**Tabs:** Search (default) · Compare Retrievers · Evaluation · Architecture

LLM generation is **intentionally omitted** from the public demo (evidence-first, deployable without Ollama).

### VPS / public HTTPS

Full production layout (systemd + Caddy, localhost-only Streamlit, private vectorstore): see [docs/deployment.md](docs/deployment.md) and templates under `deploy/`.

### Offline sample (no corpus)

```bash
legal-ai demo
```

Uses committed fixtures only — not the full 14k interactive demo.

### Live Demo URL

Not live yet. Intended hostname after VPS verification:
`https://legal-ai.abhinavsikhwal.com` — keep the badge/link as a placeholder
until HTTPS smoke passes.

Recruiter path: [docs/recruiter_walkthrough.md](docs/recruiter_walkthrough.md) · Portfolio copy: [docs/portfolio_blurb.md](docs/portfolio_blurb.md)

---

## Evaluation methodology

- Benchmark version: **`v0.9-source-reviewed`**
- Exact Act+Section match scoring
- Leakage-safe grouped split (zero dev/test group overlap)
- Development: 132 records / 123 answerable
- Held-out: 50 records / 45 answerable / 5 no-answer challenge
- Final Hybrid RRF frozen **before** held-out evaluation
- No calibrated abstention rule claimed for no-answer queries

Artifacts under `results/` (machine-readable). Do not retune against `benchmark/test_v0.9.jsonl`.

<details>
<summary>Historical pre-cleanup baseline</summary>

An older 21-query Phase 2A baseline used the pre-cleanup **69,357**-vector corpus and is **not** comparable with the current 14,146-vector / v0.9 evaluation. See `results/retrieval_baseline.json` and `results/README.md`.
</details>

---

## Local setup

```bash
git clone https://github.com/abhisikhwal/india-legal-ai.git
cd india-legal-ai
python -m venv .venv
# Windows: .venv\Scripts\activate
source .venv/bin/activate
pip install -e ".[dev]"
```

### Full-corpus demo (requires local PDFs)

```bash
# Place central-law PDFs in data/raw/central/
python -c "from legal_ai.ingestion.indexer import build_vectorstore; build_vectorstore()"
LEGAL_AI_DEMO_MODE=true streamlit run streamlit_app.py
```

### API

```bash
legal-ai serve
# http://localhost:8000/docs  — /ping /health /info /intents /stats /query
```

---

## Limitations

- Research/demo system — **not legal advice**
- Curated corpus — not complete Indian legislation
- Retrieval can return wrong or nearby sections
- Benchmark has AI-assisted source review, **not** legal-expert validation
- No calibrated abstention for unsupported questions
- Optional generation (if enabled elsewhere) is secondary and not authoritative
- Latency depends on runtime environment (~25 ms warm p50 quoted from local evaluation)

---

## Project context

Portfolio / applied IR project demonstrating hybrid retrieval engineering, reproducible evaluation, and an inspectable public demo. Not a production legal product.

---

## License

MIT — see [LICENSE](LICENSE). Document redistribution of raw statutes is a separate concern; this repo does not claim verified public-domain redistribution rights for the PDF corpus.

---

## Author

**Abhinav Sikhwal**  
[LinkedIn](https://www.linkedin.com/in/abhinav-sikhwal/) · [GitHub](https://github.com/abhisikhwal)
