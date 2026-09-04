# India Legal AI — Retrieval Benchmark

**Current evaluable benchmark:** `v0.9-source-reviewed`

| Split | Records | Notes |
|-------|--------:|-------|
| `dev_v0.9.jsonl` | 132 | 123 answerable |
| `test_v0.9.jsonl` | 50 | 45 answerable + 5 no-answer challenge |
| Review method | | AI-assisted source-evidence review (not human/legal-expert verified) |

Exact Act+Section scoring · grouped split (zero dev/test group overlap) ·
config frozen before held-out evaluation. See also `results/README.md`.

---

## Phase 3A: Benchmark Infrastructure

This directory contains the retrieval benchmark framework for India Legal AI.
The goal of this phase was to create a benchmark worth trusting **before** using it
to evaluate or tune retrieval systems.

---

## Files

| File | Description |
|------|-------------|
| `legacy_21.jsonl` | Historical 21-query sanity-check set (Phase 2A baseline) |
| `candidates.jsonl` | Source-grounded candidate pool (v0.9 after AI source review) |
| `test_v0.9.jsonl` | Frozen evaluable held-out test (AI-assisted source-reviewed) |
| `dev_v0.9.jsonl` | Frozen development split |
| `review_required.jsonl` | Uncertain records excluded from evaluable test metrics |
| `rejected_from_test_review.jsonl` | Audit trail of REJECT removals |
| `benchmark_metadata.json` | Version, corpus hashes, review method, counts |
| `reviews/` | Original AI-assisted review-pack audit trail |
| `README.md` | This file |

---

## 1. Legacy Sanity-Check Set (`legacy_21.jsonl`)

The 21 queries in `legacy_21.jsonl` are extracted **verbatim** from
`scripts/evaluate.py` EVAL_SET. They represent the Phase 2A baseline:

```
Hit@1 = 47.6%   Hit@3 = 52.4%   Hit@5 = 52.4%   (21 queries)
```

> ⚠️ **LEGACY PRE-CORPUS-CLEANUP BASELINE**
>
> This result was produced against the **old 69,357-vector corpus** built
> before Phase 4A.  The current canonical corpus has **14,146 indexed chunks**
> (v2.1-phase4a-integrity chunker) after eliminating ~55,000 duplicate/empty
> chunks and 7 year-as-section false matches.
>
> **Do not compare this result directly with future retrieval experiments**
> run against the 14,146-vector cleaned corpus.  The two corpora have
> different vector counts, different deduplication, and different chunk IDs.
> A new benchmark performance number must be established from scratch against
> the cleaned corpus using the 197-candidate benchmark framework (Phase 3).
>
> `results/retrieval_baseline.json` must remain **byte-for-byte unchanged**.
> It is historical evidence, not a tuning target.

These are retained as a **sanity-check set** — a regression guard to detect
degradation after any system change.

**Do NOT use this set as the primary development or test benchmark.**
It is too small, lacks stratification, covers only criminal law and Constitution,
and was used to calibrate the Phase 2A threshold.

The baseline JSON is at `results/retrieval_baseline.json` and must remain
byte-for-byte unchanged throughout Phase 3.

---

## 2. Candidate Pool (`candidates.jsonl`)

### What candidates are

Candidates are **programmatically generated, source-grounded** benchmark
queries that have NOT yet been human-verified.

Every **positive** candidate (answerable=true) originates from an actual
section in the current audited corpus (133 PDFs, 14,146 indexed chunks
(Phase 4A integrity — chunker v2.1-phase4a-integrity)).

Every record carries full provenance:
- `source_document` — filename in `data/corpus_manifest.csv`
- `source_section` — section number used to construct the query
- `source_basis` — the actual heading / excerpt used

### What candidates are NOT

- Candidates are not final ground-truth labels.
- `verification_status="candidate"` means: generated, not yet reviewed.
- Candidates have NOT been confirmed against actual section text.
- Do not use candidates to report benchmark performance claims.

### How candidates were created

1. Section headings and well-known statutory text were used to generate query wording.
2. For each query type (definition, punishment, procedure, etc.), deterministic
   templates and careful paraphrasing were applied.
3. Ground truth sections were taken from the source material used to create each
   query — not from LLM generation.
4. Candidate queries were then checked for uniqueness (no duplicate query strings,
   no duplicate IDs).
5. No LLM was used to establish ground-truth sections.

To regenerate:
```bash
python scripts/build_candidates.py
```

---

## 3. Benchmark Schema

Each record uses the following fields:

| Field | Type | Description |
|-------|------|-------------|
| `id` | string | Unique identifier (e.g. `c001`, `legacy_01`) |
| `query` | string | The natural-language query |
| `expected_sections` | list[str] | Acceptable section numbers |
| `expected_acts` | list[str] \| null | Act code(s), or null = any act |
| `query_type` | string | Controlled taxonomy (see §4) |
| `legal_domain` | string | Controlled taxonomy (see §5) |
| `difficulty` | string | `easy` / `medium` / `hard` |
| `answerable` | bool | False for no-answer / challenge queries |
| `source_document` | string \| null | Filename in corpus manifest |
| `source_section` | string \| null | Section used to construct the query |
| `source_basis` | string | Excerpt / heading from the source |
| `split` | string \| null | `"dev"` / `"test"` / null (not yet split) |
| `verification_status` | string | `candidate` / `source_validated` / `human_verified` / `rejected` |
| `notes` | string | Free-text notes |

### `verification_status` values

| Value | Meaning |
|-------|---------|
| `candidate` | Programmatically generated; provenance recorded but not checked against source text |
| `source_validated` | A reviewer confirmed the source document + section exists and the query maps to it |
| `human_verified` | A human reviewer confirmed both provenance AND query wording accuracy; must be set explicitly with `--mark-verified` |
| `rejected` | Removed from pool (kept for audit trail) |

**`human_verified` is NEVER set automatically.** Use:
```bash
python -m legal_ai.evaluation.review --mark-verified c001
```
only after independently reading the actual section text.

---

## 4. Query Type Taxonomy

| Type | Description |
|------|-------------|
| `definition` | "What does X mean in law?" |
| `punishment` | "What is the penalty for X?" |
| `penalty_range` | "What is the minimum/maximum/range of punishment for X?" |
| `procedure` | "How is X investigated, reported, or tried?" |
| `bail` | "What are the bail conditions for X?" |
| `safeguard` | "What are the exceptions, defences, or rights in X?" |
| `statute_lookup` | "What does Section N say?" / "What does Act A Section N provide?" |
| `offence_scope` | "What acts constitute offence X?" |
| `cross_reference` | "How do Act A and Act B relate on topic X?" |
| `general_semantic` | Open-ended queries not fitting the above categories |
| `no_answer` | Queries unanswerable from the current corpus |

---

## 5. Legal Domain Taxonomy

Domains are assigned based on the Act's primary subject matter:

| Domain | Example Acts |
|--------|-------------|
| `criminal` | IPC 1860, BNS 2023, CrPC 1973, POCSO 2012, NDPS 1985 |
| `constitutional` | Constitution, RTI Act 2005, RTE Act 2009 |
| `civil_procedural` | CPC 1908, Limitation Act 1963, Arbitration & Conciliation 1996, Evidence Act 1872 |
| `corporate` | Companies Act 2013, Competition Act 2002, IBC 2016 |
| `labour` | Industrial Disputes Act 1947, Minimum Wages Act 1948, Factories Act 1948 |
| `environment` | EPA 1986, Water Act 1974, Wildlife Protection Act 1972, NGT Act 2010 |
| `information_technology` | IT Act 2000, Telecom Act 2023 |
| `intellectual_property` | Copyright Act 1957, Patents Act 1970, Trade Marks Act 1999 |
| `tax` | Income Tax Act 1961, GST Acts 2017, Customs Act 1962 |
| `financial_regulatory` | FEMA 1999, PMLA 2002, Benami Act 1988, Banking Regulation Act 1949 |
| `family` | Hindu Marriage Act 1955, Maintenance Orders Act 1921 |
| `consumer` | Consumer Protection Act 2019, Food Safety Act 2006 |
| `other` | Advocates Act 1961, Notaries Act 1952, etc. |

Domains were assigned from the Act's title and verified content —
not from filename alone for ambiguous cases.

---

## 6. Dev/Test Splitting Plan

**The final dev/test split has NOT been performed yet.**

All candidates have `split: null`.

Proposed split:
- **~65% development set** — used for system tuning, threshold calibration
- **~35% held-out test set** — used only for final benchmark reporting

The split must be:
- Stratified across `legal_domain`, `query_type`, and `difficulty`
- Performed deterministically (fixed random seed)
- Reviewed before finalising

The held-out test set must NEVER be used to:
- Choose retrieval thresholds (`MAX_COSINE_DISTANCE`)
- Choose BM25 weights
- Choose RRF fusion constants
- Select or tune rerankers

Once the split is performed, the test set IDs will be recorded in a
`benchmark/split_manifest.json` file.

---

## 7. Benchmark Leakage Prevention

Leakage risks and mitigations:

| Risk | Mitigation |
|------|-----------|
| Optimising against test set | Split not yet created; threshold set from Phase 2A without any candidate exposure |
| Ground truth from LLM | Ground truth always from source section heading/text — LLM not used for labels |
| Repeating legacy 21 in new benchmark | candidates.jsonl uses different query strings; cross-checked via duplicate-query test |
| Auto-marking as verified | `human_verified` status requires explicit `--mark-verified` CLI call |

---

## 8. Review Workflow

### Interactive CLI

```bash
python -m legal_ai.evaluation.review
```

Displays each candidate one at a time. Actions: `[A]pprove  [E]dit  [R]eject  [S]kip  [Q]uit`.

### CSV-based review

```bash
# Export CSV for offline review
python -m legal_ai.evaluation.review --export-csv

# Fill in reviewer_decision (APPROVE/REJECT/EDIT) and reviewer_notes in the CSV
# Then import:
python -m legal_ai.evaluation.review --import-csv

# After independent source-text confirmation, mark a record human_verified:
python -m legal_ai.evaluation.review --mark-verified c001
```

---

## 9. Candidate Validation

```bash
python -m legal_ai.evaluation.validator
```

Checks: schema validity, duplicate IDs, duplicate queries, duplicate
(act+section) targets, source document presence in corpus manifest.

Note: confirming that a source document exists in the manifest does NOT
confirm that the specific section text is accurate. That requires human review.

---

## 10. No-Answer Subset

Records with `answerable: false` represent queries unanswerable from
the current corpus. Examples:
- State-specific laws not in the central corpus
- Acts not yet included in the index
- Regulatory instruments (not statutes)

No-answer accuracy will only become meaningful after:
1. Retrieval abstention is implemented (threshold calibration)
2. The threshold is calibrated on the development set (not the held-out test)

Do not report no-answer accuracy metrics until Phase 3B+.

---

## 11. Known Limitations

- The held-out set underwent **AI-assisted source-evidence review** against
  the supplied statutory excerpts. It has **not** been independently
  validated by a legal expert.
- Do **not** describe this benchmark as `human_verified`, expert-verified,
  or lawyer-verified.
- `review_status="ai_source_reviewed"` means AI-assisted source review only.
- `verification_status="human_verified"` must only be set after explicit
  human/legal-expert review via the review workflow.
- Development records remain largely unreviewed at the source-evidence level.
- No-answer accuracy still requires abstention calibration on **dev** only.
- The corpus covers 133 Central Government Acts; state laws, delegated legislation,
  and recent circulars are not indexed.
- Section-level ground truth assumes sections are individually indexed as chunks;
  very short sections may be merged with adjacent sections by the chunker.
- Some Acts (e.g. IPC §66A IT Act) have been struck down by courts — the corpus
  may contain the original text but the legal position has changed.
- The `criminal` domain is heavily over-represented because IPC, CrPC, and
  BNS 2023 are among the richest Acts.
- Cross-reference queries (type `cross_reference`) are the hardest to evaluate
  as they may require multiple retrieved sections to be considered correct.

---

## 12. v0.9 Source-Reviewed Held-Out Freeze

**Benchmark version:** `v0.9-source-reviewed`

Frozen artifacts:

| File | Description |
|------|-------------|
| `test_v0.9.jsonl` | Evaluable held-out test (AI source-reviewed APPROVE+EDIT only) |
| `dev_v0.9.jsonl` | Development split (unchanged assignments; not refilled from test) |
| `review_required.jsonl` | UNCERTAIN records quarantined from evaluable metrics |
| `rejected_from_test_review.jsonl` | Audit trail of REJECT removals |
| `reviews/test_review_pack_reviewed.csv` | External AI-assisted review decisions |

Review method: `AI_ASSISTED_SOURCE_REVIEW` / `ai_source_reviewed`.

Quality was preferred over maintaining a fixed held-out size of 65.
Do **not** run retrieval against the held-out test set until retrieval
designs are chosen on development data only.
