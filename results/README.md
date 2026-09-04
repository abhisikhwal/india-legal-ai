# Results — India Legal AI Retrieval Bake-off (Phase 5)

This directory stores machine-readable retrieval experiment outputs.

The held-out set is an **AI-assisted source-evidence reviewed** benchmark
(`v0.9-source-reviewed`). It is **not** human-verified or lawyer-verified.

Corpus identity for all Phase 5 numbers below:

- indexed vectors: **14,146**
- `corpus_content_sha256`: `8c2e18c9c9848271f952a55e891157013aef3f1481a8410e860b6a17ce88c590`
- embedding model: `all-MiniLM-L6-v2`

---

## A. LEGACY PRE-CLEANUP RESULT

File: `retrieval_baseline.json`

| Item | Value |
|------|-------|
| Queries | 21 (legacy sanity set) |
| Corpus | old **69,357**-vector build |
| Hit@1 / Hit@3 / Hit@5 | 47.6% / 52.4% / 52.4% |

**Not comparable** to current cleaned-corpus / v0.9 benchmark numbers.
Do not cite it as an improvement baseline for Phase 5.

---

## B. DEVELOPMENT EXPERIMENTS (`benchmark/dev_v0.9.jsonl`)

Evaluated on **123 answerable** development queries (9 no-answer excluded from
Hit@k / MRR). Ranking metrics use exact `(act, section)` identity.

| System | Hit@1 | Hit@3 | Hit@5 | MRR | warm p50 (ms) | warm p95 (ms) |
|--------|------:|------:|------:|----:|--------------:|--------------:|
| Dense | 0.268 | 0.382 | 0.447 | 0.339 | ~9 | ~10 |
| BM25 (Okapi) | 0.228 | 0.350 | 0.406 | 0.310 | ~13 | ~18 |
| Hybrid RRF (k=60) | 0.285 | 0.398 | 0.447 | 0.361 | ~25 | ~30 |
| Hybrid RRF (k=40, selected) | **0.285** | **0.398** | **0.455** | **0.363** | ~25 | ~30 |

Files:

- `dev_dense_v0.9.json`
- `dev_bm25_v0.9.json`
- `dev_hybrid_rrf_v0.9.json`
- `dev_bakeoff_analysis_v0.9.json`
- `dev_hybrid_rrf_k{40,60,80}_probe.json` (tiny DEV-only `rrf_k` probe)

### Reranker

**Not used.** Hybrid already improved Hit@1 and MRR over dense/BM25 on DEV.
A cross-encoder would add latency/complexity without clear time-boxed headroom.

### Selection

Frozen before any test run in:

`final_retrieval_config_v0.9.json`

Selected: **Hybrid RRF** with `rrf_k=40`, dense/BM25 depths 50, equal weights,
BM25 `k1=1.5`, `b=0.75`.

---

## C. FINAL HELD-OUT RESULT

File: `test_final_v0.9.json`  
Error analysis: `test_error_analysis_v0.9.json`

Evaluated **once** after configuration freeze on the AI-assisted
source-evidence reviewed held-out set (`test_v0.9.jsonl`).

| Split | Count |
|-------|------:|
| Evaluable held-out records | 50 |
| Answerable (scored) | 45 |
| No-answer (not scored as abstention) | 5 |

### Answerable metrics (45 queries)

| Metric | Value |
|--------|------:|
| Hit@1 | **0.533** |
| Hit@3 | **0.711** |
| Hit@5 | **0.711** |
| MRR | **0.622** |
| warm p50 latency | ~25 ms |
| warm p95 latency | ~30 ms |

### No-answer handling

The 5 no-answer queries are a **challenge subset**. No abstention rule was
frozen before the test run, so they are **not** scored as correct/incorrect
abstentions.

### Error analysis (13 misses @5)

Dominant labels (analysis only — **no post-test tuning**):

| Label | Count |
|-------|------:|
| WRONG_NEARBY_SECTION | 9 |
| RIGHT_ACT_WRONG_SECTION | 2 |
| SEMANTIC_MISS | 1 |
| OTHER | 1 |

Representative pattern: the correct Act is often retrieved, but an adjacent
or related section outranks the labelled target (nearby-section confusion),
sometimes aggravated by footnote/amendment text in extracted chunks.

---

## Reproducing

```bash
# DEV bake-off only (does not touch test)
python scripts/phase5_bakeoff_dev.py

# Held-out is one-shot after freeze — do not re-tune afterward
python scripts/phase5_run_heldout_once.py
```
