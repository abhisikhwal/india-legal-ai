# Demo capture guide

Capture assets for GitHub/portfolio without fabricating UI.

## Screenshot (still)

1. Start the full-corpus demo locally:
   ```bash
   set LEGAL_AI_DEMO_MODE=true
   streamlit run streamlit_app.py
   ```
2. Open the **Search** tab.
3. Click example domain **criminal** (or paste `What is anticipatory bail?`).
4. Press **Search**.
5. Expand **Why this result?** on the primary card.
6. Capture the viewport (≈1280×800) showing:
   - title + disclaimer
   - primary Act/Section card
   - diagnostics expander open

Save as `docs/assets/demo_search.png` (create the folder when capturing).

## Short GIF / screen recording (~10–15s)

Ideal sequence:

1. Type a legal query
2. Press **Search**
3. Primary Act+Section appears
4. Expand **Why this result?**
5. Switch to **Compare Retrievers** and run the same query briefly

Tools: OS screen recorder, Kap, or Peek. Prefer muted GIF/MP4 under ~8 MB.

Save as `docs/assets/demo_walkthrough.gif`.

## Notes

- Do not fabricate screenshots.
- Do not include personal paths, secrets, or local absolute Windows paths in the frame.
- Prefer a light theme (matches `.streamlit/config.toml`).
