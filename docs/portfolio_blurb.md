# Portfolio blurb — India Legal AI

## Project card (Markdown / HTML-friendly)

**India Legal AI**

Evidence-first retrieval over Indian statutory law using dense semantic search,
BM25 and Reciprocal Rank Fusion.

| CTA | Target |
|-----|--------|
| Live Demo | `https://legal-ai.abhinavsikhwal.com` *(add only after VPS smoke test)* |
| GitHub | repository URL |
| Evaluation | README Evaluation section / Evaluation tab |

---

## A. One-line

Evidence-first retrieval over Indian statutory law using dense search, BM25, and reciprocal-rank fusion.

## B. ~50 words (40–60)

India Legal AI retrieves Act+Section evidence from a curated corpus of Indian central statutes. It combines MiniLM dense retrieval with Okapi BM25 via Reciprocal Rank Fusion, exposes inspectable ranking diagnostics, and evaluates with a leakage-safe, source-grounded benchmark using exact Act+Section scoring. The interactive demo is research-oriented and not legal advice.

## C. Technical bullets

- Built hybrid dense/BM25 retrieval with RRF over 14k+ canonical statutory provisions.
- Designed a source-grounded, leakage-safe evaluation framework with exact Act+Section scoring.
- Exposed ranking provenance and Dense vs BM25 vs Hybrid comparison through a Streamlit demo (FastAPI-compatible package).

## D. CTA labels

- Live Demo
- GitHub
- Evaluation

## E. HTML snippet (paste into a portfolio card)

```html
<article class="project">
  <h3>India Legal AI</h3>
  <p>Evidence-first retrieval over Indian statutory law using dense semantic
     search, BM25 and Reciprocal Rank Fusion.</p>
  <p>
    <a href="https://legal-ai.abhinavsikhwal.com">Live Demo</a>
    <a href="GITHUB_URL_PLACEHOLDER">GitHub</a>
    <a href="GITHUB_URL_PLACEHOLDER#evaluation">Evaluation</a>
  </p>
</article>
```

Replace GitHub URLs as needed. Enable the Live Demo href only after
`https://legal-ai.abhinavsikhwal.com` passes HTTPS smoke (hostname documented,
not claimed live in README until then).
