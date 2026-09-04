# data/ — Corpus and Derived Data

This directory holds the legal corpus, derived intermediates, and the
audited corpus manifest.  Most content is **not committed** to the
repository due to size; this README explains what lives here and how to
regenerate it.

---

## Directory Layout

```
data/
├── corpus_manifest.csv        ← COMMITTED — audited corpus record (see below)
├── raw/
│   └── central/               ← NOT COMMITTED — source PDFs (133 files)
├── vectorstore/
│   └── central/               ← NOT COMMITTED — ChromaDB vector index
├── processed/
│   └── central/
│       ├── extracted_chunks.jsonl  ← NOT COMMITTED — 69,357 text chunks
│       └── summaries.jsonl         ← NOT COMMITTED — partial summaries
├── parsed_structured/         ← NOT COMMITTED — structured JSON (8 sample acts shipped)
└── parsed_enriched/           ← NOT COMMITTED — enriched JSON intermediates
```

---

## corpus_manifest.csv

The manifest is an audited, reproducible record of every source PDF in
`data/raw/central/`.

| Field | Description |
|-------|-------------|
| `document_id` | Normalised identifier (filename stem, lowercase) |
| `filename` | Original PDF filename |
| `act_name` | Inferred act title (from first page or override) |
| `year` | Enacted year |
| `jurisdiction` | `Central` for all entries |
| `document_type` | `act`, `code`, `constitution`, etc. |
| `sha256` | SHA-256 hash of the PDF file |
| `size_kb` | File size in kilobytes |
| `status` | `VALID` or `SCANNED_NO_TEXT` |
| `source_url` | Public source URL if known |
| `notes` | Audit flags or overrides applied |

**Regenerate and audit the manifest:**

```bash
python scripts/build_manifest.py             # regenerate from raw/ PDFs
python scripts/build_manifest.py --audit-only  # audit existing manifest
```

---

## Source PDFs (`data/raw/central/`)

Source PDFs are **not distributed** in this repository due to file size.
They are publicly available from [India Code](https://www.indiacode.nic.in/)
and other official government sources.

**Corpus summary (as of Phase 2A baseline):**

- 133 source PDF files
- 132 documents produce extractable text chunks
- 1 document is scanned (no machine-readable text): `tribhuvan_uni_act_2025.pdf`
- Year range: 1860 – 2025
- 69,357 text chunks indexed in ChromaDB

---

## Vector Store (`data/vectorstore/central/`)

The ChromaDB index is regenerated locally from the source PDFs.
The collection uses **cosine distance** (`hnsw:space=cosine`).

**Rebuild:**

```bash
# Option A — via Python API (canonical path)
from app.backend.statutes import build_vectorstore
build_vectorstore()

# Option B — via scripts pipeline
python scripts/smart_extractor.py       # PDF → JSONL
python scripts/vectorstore_builder.py   # JSONL → ChromaDB (cosine)
```

---

## Section Summaries (`data/processed/central/summaries.jsonl`)

Pre-generated section summaries created using Ollama / Mistral.

**Coverage (Phase 2A verified):**

- Total summaries: 13,640 matched to current corpus + 124 orphan records
- Unique source documents represented: **27 of 133** corpus acts
- Summary coverage of canonical (file, section) pairs: **~22.6%**
- Classification: **LEGACY PARTIAL** — generated from an earlier corpus
  build; covers only a subset of the current 133-act corpus.

> The remaining ~77% of section pairs have no pre-generated summary.
> Query responses for unsummarised sections use the raw extracted text.

**Do not rely on summaries alone for full-corpus coverage.**
Regenerating summaries for all 133 acts requires substantial LLM
inference time (Ollama / Mistral locally or OpenAI API).

---

## Derived Intermediates

| Path | Description | Regenerate with |
|------|-------------|-----------------|
| `parsed_structured/` | Structured JSON (8 sample acts committed) | `smart_extractor.py` |
| `parsed_enriched/` | Enriched JSON with keywords | `smart_extractor.py` |
| `processed/central/extracted_chunks.jsonl` | All 69,357 text chunks | `smart_extractor.py` |
