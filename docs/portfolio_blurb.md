# Portfolio blurb — India Legal AI

## A. One-line

Evidence-first retrieval over Indian statutory law using dense search, BM25, and reciprocal-rank fusion.

## B. ~50 words

India Legal AI retrieves Act+Section evidence from a curated corpus of Indian central statutes. It combines MiniLM dense retrieval with Okapi BM25 via Reciprocal Rank Fusion, exposes inspectable ranking diagnostics, and evaluates with a leakage-safe, source-grounded benchmark using exact Act+Section scoring. The interactive demo is research-oriented and not legal advice.

## C. Technical bullets

- Built hybrid dense/BM25 retrieval with RRF over 14k+ canonical statutory provisions.
- Designed a source-grounded, leakage-safe evaluation framework with exact Act+Section scoring.
- Exposed ranking provenance and Dense vs BM25 vs Hybrid comparison through a Streamlit demo (FastAPI-compatible package).

## D. CTA labels

- Live Demo
- GitHub
- Evaluation
