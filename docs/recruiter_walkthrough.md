# Recruiter walkthrough (~60 seconds)

Research/demo system. **Not legal advice.**

1. **Search** — open the app, try `What is anticipatory bail?` (or another example domain). Confirm a primary **Act + Section** card with a statutory excerpt.
2. **Evidence** — expand **Full statutory text** and skim the excerpt styling (source text vs UI chrome).
3. **Why this result?** — open diagnostics: final rank, RRF score, dense/BM25 ranks. Note RRF is not a probability.
4. **Compare Retrievers** — run the same query; scan Dense / BM25 / Hybrid side-by-side rankings.
5. **Evaluation** — check DEV comparison (n=123) and the **separate** held-out block (n=45), including the AI-assisted source-review disclosure.

Optional: Architecture tab for corpus counts (14,146 indexed) and the RRF flowchart.
