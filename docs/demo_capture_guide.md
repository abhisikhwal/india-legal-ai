# Demo capture guide

Capture assets for GitHub/portfolio **after** the public HTTPS demo works.
Do not fabricate screenshots or GIFs.

## Preferred: capture from the live public URL

Target length: **10–20 seconds**.

Recommended sequence:

1. Open **Search** on the public demo
2. Search a legal question (e.g. `What is anticipatory bail?` or an example domain)
3. Show the primary Act+Section result card
4. Expand **Why this result?**
5. Switch to **Compare Retrievers** and run the same query briefly
6. Briefly show **Evaluation** (DEV table + held-out metrics)

Tools: OS screen recorder, Kap, Peek, or browser DevTools recorder.
Prefer muted GIF/MP4 under ~8 MB.

Save as:

- `docs/assets/demo_walkthrough.gif` (or `.mp4`)
- `docs/assets/demo_search.png` (still, ≈1280×800)

## Local fallback (full corpus on your machine)

```bash
# Windows
set LEGAL_AI_DEMO_MODE=true
streamlit run streamlit_app.py

# Linux / macOS
export LEGAL_AI_DEMO_MODE=true
streamlit run streamlit_app.py
```

Then follow the same six-step sequence.

## Notes

- Do not include personal paths, secrets, private IPs, or local Windows paths in the frame.
- Prefer the light theme (matches `.streamlit/config.toml`).
- Show the disclaimer: Research/demo system. Not legal advice.
