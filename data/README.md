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
├── corpus_fingerprint.json    ← COMMITTED — build fingerprint (see below)
├── corpus_chunk_stats.json    ← COMMITTED — per-PDF chunk counts
├── raw/
│   └── central/               ← NOT COMMITTED — source PDFs (133 files)
├── vectorstore/
│   └── central/               ← NOT COMMITTED — ChromaDB vector index (cosine)
├── processed/
│   └── central/
│       ├── extracted_chunks.jsonl  ← NOT COMMITTED — legacy chunk JSONL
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

## corpus_fingerprint.json  (Phase 4A — updated Phase 4A integrity)

Committed corpus build fingerprint written automatically by
`build_vectorstore()`.  Use it to detect staleness or mismatches between
live vectorstore chunk IDs and benchmark `source_chunk_id` references.

```json
{
  "chunker_version": "v2.1-phase4a-integrity",
  "build_date_utc": "...",
  "source_pdf_count": 133,
  "total_chunks": 14147,
  "non_empty_chunks": 14146,
  "empty_chunks": 1,
  "manifest_sha256": "...",
  "corpus_content_sha256": "8c2e18c9c9848271f952a55e891157013aef3f1481a8410e860b6a17ce88c590"
}
```

| Field | Description |
|-------|-------------|
| `chunker_version` | Chunker code version used for this build |
| `build_date_utc` | Build timestamp (metadata only — does NOT affect content hash) |
| `corpus_content_sha256` | **Deterministic** SHA-256 over sorted `(act_code, section, text)` triples. Identical corpus content => identical hash across separate builds. Changes whenever any section text changes. |
| `manifest_sha256` | SHA-256 of `corpus_manifest.csv` |

If `chunker_version` differs from the current canonical value in
`src/legal_ai/ingestion/chunker.py`, or if `corpus_content_sha256` differs
from the expected value, the vectorstore and benchmark provenance must be
regenerated.

---

## Source PDFs (`data/raw/central/`)

Source PDFs are **not distributed** in this repository due to file size.
They are publicly available from [India Code](https://www.indiacode.nic.in/)
and other official government sources.

**Corpus summary (Phase 4A integrity — canonical chunker v2.1-phase4a-integrity):**

| Metric | Value |
|--------|-------|
| Source PDF files | 133 |
| Text-producing documents | 132 |
| Scanned / no machine-readable text | 1 (`ArbitrationandConciliation_2016.pdf`) |
| Year range | 1860 – 2025 |
| Total section-level chunks | 14,147 |
| Non-empty chunks (indexed) | 14,146 |
| Empty chunks (skipped) | 1 (cross-reference false match — see below) |
| ChromaDB vectors | 14,146 |
| `corpus_content_sha256` | `8c2e18c9c9848271f952a55e891157013aef3f1481a8410e860b6a17ce88c590` |

> **Phase 4A change**: The canonical chunker (`chunker.py`) was repaired
> in Phase 4A to eliminate ~55,000 duplicate/empty chunks caused by:
> 1. Table of Contents entries creating empty-text duplicate sections.
> 2. Bare page numbers (e.g. `"7"`) being matched as section headings.
> 3. `uuid4()` chunk IDs making provenance non-reproducible across rebuilds.
>
> **Phase 4A integrity fix**: Additionally, year-like 4-digit numbers
> (1800–2099) appearing as `"NNNN."` in Indian legislation footnotes were
> falsely matched as section headings (e.g. `"2013."` in a commencement
> clause, `"1950."` in an amendment reference).  A `_YEAR_RE` filter now
> rejects these as section headings and treats them as body text.
> This eliminated 7 additional false empty-chunk records.
>
> Chunk IDs are now deterministic: `sha256(f"{act_code}::{section}")[:32]`.
> All 183 answerable benchmark records have `provenance_status=valid`.
>
> **The 1 remaining empty chunk** is `excise_act_1944 §113` — a genuine
> false-section-match where a cross-reference `"s. 113"` in a body note
> was split across PDF lines, causing `"113."` to appear as a standalone
> section heading with no body text.  This does not affect any benchmark
> candidate and cannot be fixed without special-casing section numbers.

---

## Canonical Chunker (`src/legal_ai/ingestion/chunker.py`)

Version: **v2.1-phase4a-integrity**

### Chunk ID semantics

Two separate identifiers capture location and content:

| Identifier | Meaning | Changes when |
|-----------|---------|-------------|
| `source_chunk_id` | Stable **location** identifier: `sha256(f"{act_code}::{section}")[:32]` | Act code or section number changes |
| `source_text_sha256` | **Content version** identifier: `sha256(text)` | Extracted section text changes (corrections, re-extraction, amendments) |

Rebuilding the corpus from the same PDFs always produces the same
`source_chunk_id` values.  `source_text_sha256` changes if the extracted
text of a section changes between builds (e.g. after a chunker fix).

### Deduplication scope

Deduplication is **strictly scoped per act_code** (i.e., per source PDF).
`IPC §10` and `BNS §10` have different `act_code` values (`ipc_1860` vs
`bns_2023`) and therefore different chunk IDs and independent deduplication.
Cross-document collapse is impossible by design.

### Algorithm (Acts only)

1. Open PDF with PyMuPDF (fitz).
2. Match each line against `SECTION_RE` — requires a dot separator and at
   least one character of section number (`\d{1,4}[A-Za-z]{0,2}[.]`).
   Bare page numbers (no dot) do not match.
3. **Year filter**: if the matched section number is in the range 1800–2099,
   treat the line as body text continuation instead of a new section.
   Year-like numbers appear in Indian legislation footnotes (e.g. `"A.O. 1950."`,
   `"on the 5th day of July, 2013."`) and are not real section numbers.
4. On a real section match, **save** the current section and start a new one.
   The inline title text (group 3) **seeds** `current_text` so that even a
   Table of Contents entry produces a non-empty chunk.
5. Non-section lines append to the current section's body text across
   page boundaries.
6. After all pages are processed, **deduplicate** by section number keeping
   the chunk with the longest text.  This always prefers the full body-text
   chunk (later in the PDF) over the minimal TOC entry (early pages).
7. Assign **deterministic IDs**: `sha256(f"{act_code}::{section}")[:32]`.
8. Return all chunks.  The indexer skips chunks with empty text.

Non-act documents (rules, notifications, circulars) are chunked
page-by-page with deterministic IDs.

---

## Vector Store (`data/vectorstore/central/`)

The ChromaDB index is regenerated locally from the source PDFs.
The collection uses **cosine distance** (`hnsw:space=cosine`).

**Rebuild (canonical path):**

```bash
python -c "from legal_ai.ingestion.indexer import build_vectorstore; build_vectorstore()"
```

This re-extracts all 133 PDFs, embeds 14,146 non-empty chunks with
`all-MiniLM-L6-v2`, writes them to ChromaDB, and updates
`data/corpus_fingerprint.json` (including `corpus_content_sha256`).

---

## Scanned / No-Text Document

**`ArbitrationandConciliation_2016.pdf`** — confirmed scanned PDF.
PyMuPDF extracts zero text pages; chunk count = 0.

OCR is documented as a future enhancement.  This document is excluded
from the vectorstore and from benchmark candidates.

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

---

## Derived Intermediates

| Path | Description | Regenerate with |
|------|-------------|-----------------|
| `corpus_fingerprint.json` | Corpus build fingerprint | `build_vectorstore()` |
| `corpus_chunk_stats.json` | Per-PDF chunk counts | `tmp_rebuild.py` (dev only) |
| `parsed_structured/` | Structured JSON (8 sample acts committed) | `smart_extractor.py` |
| `parsed_enriched/` | Enriched JSON with keywords | `smart_extractor.py` |
