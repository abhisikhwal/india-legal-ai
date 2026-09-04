# India Legal AI

**Evidence-first retrieval over Indian statutory law.**

Hybrid dense semantic search + Okapi BM25 fused with Reciprocal Rank Fusion.
Returns ranked Act + Section statutory evidence with inspectable ranking diagnostics.

**Research/demo system. Not legal advice.**

| | |
|---|---|
| **[Live Demo](https://legal-ai.abhinavsikhwal.com)** | Interactive Search, Compare, Evaluation, Architecture |
| **[Evaluation](#results)** | Development comparison + frozen held-out metrics |
| **[Architecture](#architecture)** | Hybrid RRF pipeline |
| **[Run locally](#run-locally)** | Offline sample or full-corpus Streamlit |

![India Legal AI interactive retrieval demo](docs/assets/legal-ai-demo.png)

---

## Overview

India Legal AI is a hybrid information-retrieval system over a curated corpus of
Indian **central-law** documents. A plain-English question is mapped to ranked
statutory provisions (Act + Section), with Dense / BM25 / RRF provenance exposed
in the UI.

It is an Applied AI / NLP / IR engineering project, not a chatbot that invents
citations and not a comprehensive legal research product.

---

## Technical highlights

- Hybrid dense (`all-MiniLM-L6-v2`) + BM25 retrieval over **14,146** indexed statutory units
- Reciprocal Rank Fusion with a frozen development-selected configuration (`rrf_k=40`)
- Deterministic section-level extraction and corpus provenance hashes
- Exact Act+Section benchmark scoring with a grouped split that blocks paraphrase leakage
- AI-assisted source-evidence review of the held-out set (`v0.9-source-reviewed`)
- Inspectable Dense vs BM25 vs Hybrid rankings in Streamlit
- FastAPI package + public interactive demo

---

## Results

### Development set

n = **123** answerable queries (`benchmark/dev_v0.9.jsonl`)

| Retriever | Hit@1 | Hit@3 | Hit@5 | MRR |
|-----------|------:|------:|------:|----:|
| Dense | 26.8% | 38.2% | 44.7% | 0.339 |
| BM25 | 22.8% | 35.0% | 40.6% | 0.310 |
| Hybrid RRF | 28.5% | 39.8% | 45.5% | 0.363 |

### Frozen held-out evaluation

n = **45** answerable queries (separate from development)

| Metric | Value |
|--------|------:|
| Hit@1 | **53.3%** |
| Hit@3 | **71.1%** |
| Hit@5 | **71.1%** |
| MRR | **0.622** |

- Final Hybrid RRF config frozen in `results/final_retrieval_config_v0.9.json` **before** this one-shot test
- **No post-test tuning**
- 50 held-out records total; 5 no-answer challenge queries were **not** scored as abstention (no calibrated abstention rule was frozen)
- Local evaluation warm latency ≈ **25 ms** p50 / **30 ms** p95 (environment-dependent)

Development and held-out numbers are **different query sets**. Do not read
28.5% Hit@1 (dev) and 53.3% Hit@1 (held-out) as an improvement sequence.

The held-out set used **AI-assisted source-evidence review** against supplied
statutory excerpts. It is **not** human-, lawyer-, or legal-expert verified.

<details>
<summary>Historical pre-cleanup baseline (not comparable)</summary>

A 21-query Phase 2A sanity set was measured on the old **69,357**-vector corpus
(Hit@1 47.6% / Hit@3 52.4% / Hit@5 52.4%). Different corpus, different setup.
See `results/retrieval_baseline.json` and `results/README.md`.
</details>

---

## Architecture

**Corpus prep**

```text
PDFs  →  canonical section extraction  →  provenance / dedup  →  14,146 indexed chunks
```

**Query path**

```text
Question
   │
   ├──────────────┐
   ↓              ↓
Dense          BM25
MiniLM         Okapi lexical
depth 50       k1=1.5, b=0.75, depth 50
   │              │
   └──────┬───────┘
          ↓
     RRF Fusion (k = 40, equal weights)
          ↓
 Ranked Act + Section
          ↓
 Statutory evidence (+ ranking diagnostics)
```

| Layer | Detail |
|-------|--------|
| Dense | `all-MiniLM-L6-v2`, cosine |
| Lexical | Okapi BM25 |
| Fusion | Reciprocal Rank Fusion |
| API | FastAPI (`legal_ai.api.app`) |
| Demo | Streamlit (`streamlit_app.py`) |

---

## Interactive demo

**Public:** [https://legal-ai.abhinavsikhwal.com](https://legal-ai.abhinavsikhwal.com)

| Tab | What you can inspect |
|-----|----------------------|
| **Search** | Top Act/Section + statutory excerpt |
| **Why this result?** | Dense / BM25 / RRF ranks and scores (RRF is not a probability) |
| **Compare Retrievers** | Side-by-side Dense vs BM25 vs Hybrid |
| **Evaluation** | Artifact-backed DEV and held-out metrics |
| **Architecture** | Pipeline, corpus counts, limitations |

Quick path for reviewers: [docs/recruiter_walkthrough.md](docs/recruiter_walkthrough.md)

Generation / LLM answers are **not** part of the public demo.

---

## Evaluation methodology

Benchmark version: **`v0.9-source-reviewed`**

- Exact Act+Section identity scoring; multi-target queries supported
- Queries grouped so paraphrases of the same legal concept do not leak across splits
- Development: 132 records / 123 answerable
- Held-out: 50 records / 45 answerable / 5 no-answer challenge / 43 groups / zero group overlap with development
- Uncertain and rejected review rows excluded from evaluable held-out metrics
- Configuration frozen before held-out evaluation

Artifacts: `benchmark/` and `results/`. Do not retune against `benchmark/test_v0.9.jsonl`.

---

## Corpus and provenance

Curated corpus of Indian **central-law** documents (not all Indian law):

| Item | Count |
|------|------:|
| Source PDFs | 133 |
| Text-producing documents | 132 |
| Canonical chunks | 14,147 |
| Indexed non-empty chunks | 14,146 |
| Scanned / no-text | 1 |

`corpus_content_sha256`: `8c2e18c9c9848271f952a55e891157013aef3f1481a8410e860b6a17ce88c590`

Raw PDFs and the Chroma vectorstore are **private runtime data** (not in Git).
Full interactive search needs a synced or rebuilt index. See [docs/deployment.md](docs/deployment.md).

---

## Interfaces

### Streamlit

```bash
streamlit run streamlit_app.py
```

### FastAPI (`legal-ai serve`)

| Endpoint | Role |
|----------|------|
| `/ping` | Liveness |
| `/health` | Health |
| `/info` | Build / config summary |
| `/intents` | Intent catalogue |
| `/stats` | Index stats when available |
| `/query` | Retrieval query |

Swagger: `http://localhost:8000/docs` when serving locally.

Canonical package: `src/legal_ai/`. Older `app/backend/` paths are compatibility shims.

---

## Run locally

```bash
git clone https://github.com/abhisikhwal/india-legal-ai.git
cd india-legal-ai
python -m venv .venv
# Windows: .venv\Scripts\activate
source .venv/bin/activate
pip install -e ".[dev]"
```

### A. Offline sample (no PDFs / vectorstore)

```bash
legal-ai demo
```

Uses committed fixtures only. Not the full 14k retrieval system.

### B. Full-corpus demo (requires private index)

```bash
pip install -e ".[demo]"
# Place or sync Chroma under data/vectorstore/central/
# (or build from PDFs in data/raw/central/ via legal_ai.ingestion.indexer.build_vectorstore)
set LEGAL_AI_DEMO_MODE=true          # Windows
# export LEGAL_AI_DEMO_MODE=true     # Unix
streamlit run streamlit_app.py
```

VPS layout and transfer notes: [docs/deployment.md](docs/deployment.md).

---

## Repository structure

```text
src/legal_ai/          Canonical package (retrieval, ingestion, evaluation, api, demo)
streamlit_app.py       Public Streamlit entrypoint
benchmark/             v0.9-source-reviewed splits and metadata
results/               Frozen bake-off and held-out artifacts
tests/                 Pytest suite
deploy/                systemd / Caddy / validation templates
docs/                  Recruiter, portfolio, deployment notes
fixtures/              Offline sample chunks
```

---

## Limitations

- Research/demo system; **not legal advice**
- Curated corpus; not complete Indian legislation
- Retrieval can return wrong or nearby sections
- Benchmark has AI-assisted source review, not legal-expert validation
- No calibrated abstention for unsupported questions
- Latency depends on the runtime environment

---

## Project context

Portfolio / applied IR project: hybrid retrieval, leakage-safe evaluation, and an
inspectable public demo. Not a production legal product.

Portfolio blurb: [docs/portfolio_blurb.md](docs/portfolio_blurb.md)

---

## License

Repository **source code**: MIT ([LICENSE](LICENSE)).

External statutory PDFs are **not** redistributed in this repository. This project
does not claim redistribution rights for those documents.

---

## Author

**Abhinav Sikhwal**  
[LinkedIn](https://www.linkedin.com/in/abhinav-sikhwal/) · [GitHub](https://github.com/abhisikhwal)
