# Deployment — India Legal AI (VPS)

Research/demo system. **Not legal advice.**

**Public demo (live):** https://legal-ai.abhinavsikhwal.com

This document describes deploying the **full** frozen Hybrid RRF demo on a
private Linux VPS. Raw PDFs and Chroma indexes stay **private server data** —
never commit them to Git.

Public entrypoint:

```bash
streamlit run streamlit_app.py
```

---

## Architecture

```text
Internet
   ↓ HTTPS
Caddy (or Cloudflare → Caddy)
   ↓ reverse_proxy
Streamlit 127.0.0.1:8502   ← not bound to 0.0.0.0
   ↓
legal_ai package (frozen Hybrid RRF)
   ↓
private Chroma vectorstore (+ in-memory BM25 built from Chroma)
```

Streamlit must **not** listen on the public interface.

---

## Recommended server layout

```text
/opt/india-legal-ai/
  app/                 # git checkout (code + results/ + fixtures/)
  venv/                # python virtualenv
  data/
    vectorstore/
      central/         # PRIVATE Chroma persistent client (~GB)
    raw/
      central/         # OPTIONAL at runtime (PDFs not required for hybrid)
  logs/                # optional app logs
  run/                 # HOME for the service user (Streamlit cache)
  env.deploy           # PRIVATE EnvironmentFile (mode 0640) — not in git
```

| Path | Role |
|------|------|
| `/opt/india-legal-ai/app` | Repository working directory |
| `/opt/india-legal-ai/venv` | `pip install -e ".[demo]"` |
| `/opt/india-legal-ai/data/vectorstore/central` | `LEGAL_AI_VECTOR_DIR` |
| `/opt/india-legal-ai/data/raw/central` | `LEGAL_AI_CORPUS_DIR` (optional for search) |
| `/var/cache/india-legal-ai` | SentenceTransformer / HF model cache |

Templates live under `deploy/` (`india-legal-ai.service`, `Caddyfile.example`, …).

---

## Minimum runtime data

`retrieve_hybrid` / the public Search tab need:

| Asset | Required? | Notes |
|-------|-----------|--------|
| Chroma `data/vectorstore/central/` | **Yes** | Dense retrieval + BM25 corpus source |
| `all-MiniLM-L6-v2` weights | **Yes** | Downloaded once into HF cache, or pre-seeded |
| `results/final_retrieval_config_v0.9.json` | **Yes** | Frozen params (in git) |
| `results/dev_*.json`, `results/test_final_v0.9.json` | **Yes** | Evaluation tab (in git) |
| `data/corpus_manifest.csv` | Recommended | Human-readable Act titles (in git) |
| Raw PDFs under `data/raw/central/` | **No** for hybrid | Only needed to rebuild the index |

**Prefer transferring the existing cleaned Chroma directory** rather than rebuilding on the VPS.

Do **not** expose bulk download of the corpus or vectorstore.

---

## Inspect listeners (before choosing a port)

```bash
ss -ltnp | grep -E '8501|8502|443|80' || true
```

Preferred bind: `127.0.0.1:8502` if free. Override in systemd `ExecStart` if occupied.

---

## Environment variables

Copy `deploy/env.deploy.example` → `/opt/india-legal-ai/env.deploy` (never commit):

| Variable | Public demo value |
|----------|-------------------|
| `LEGAL_AI_DEMO_MODE` | `true` |
| `LEGAL_AI_GENERATION_ENABLED` | `false` |
| `LEGAL_AI_VECTOR_DIR` | `/opt/india-legal-ai/data/vectorstore/central` |
| `LEGAL_AI_COLLECTION` | `statutes` |
| `LEGAL_AI_EMBEDDING_MODEL` | `all-MiniLM-L6-v2` |
| `LEGAL_AI_CORPUS_DIR` | optional (PDFs not required for hybrid search) |

No API keys are required for the retrieval-only demo.

---

## Install (on the VPS)

```bash
sudo mkdir -p /opt/india-legal-ai/{data/vectorstore,data/raw,logs,run}
sudo mkdir -p /var/cache/india-legal-ai
sudo chown -R www-data:www-data /opt/india-legal-ai /var/cache/india-legal-ai

# as deploy user with write access to app/
cd /opt/india-legal-ai
git clone https://github.com/abhisikhwal/india-legal-ai.git app
cd app
python3 -m venv /opt/india-legal-ai/venv
source /opt/india-legal-ai/venv/bin/activate
pip install -U pip
pip install -e ".[demo]"
```

Verify imports:

```bash
python -c "from legal_ai.demo.helpers import load_frozen_config; print(load_frozen_config()['parameters']['rrf_k'])"
```

---

## Transfer private vectorstore (placeholders only)

From your **development machine** (paths are examples):

```bash
# Ensure nothing is listening conflict; then sync Chroma only (~GB)
rsync -avz --progress \
  ./data/vectorstore/central/ \
  deploy@YOUR_VPS_HOST:/opt/india-legal-ai/data/vectorstore/central/

# Optional: PDFs only if you want rebuild capability on the server
# rsync -avz ./data/raw/central/ deploy@YOUR_VPS_HOST:/opt/india-legal-ai/data/raw/central/
```

`scp -r` is acceptable for a one-shot copy. Prefer `rsync` for resume.

After sync:

```bash
sudo chown -R www-data:www-data /opt/india-legal-ai/data
```

---

## Startup validation (before public DNS)

```bash
source /opt/india-legal-ai/venv/bin/activate
set -a && source /opt/india-legal-ai/env.deploy && set +a
cd /opt/india-legal-ai/app
python deploy/validate_runtime.py
```

Expect `RESULT: PASS` and real hits for `What is anticipatory bail?`.
This script does **not** execute `benchmark/test_v0.9.jsonl`.

Manual one-liner:

```bash
python -c "from legal_ai.demo.retrieval_ui import run_hybrid_search; print(run_hybrid_search('What is anticipatory bail?', display_top_k=3)[0]['section'])"
```

---

## Process manager (systemd)

```bash
sudo cp /opt/india-legal-ai/app/deploy/india-legal-ai.service /etc/systemd/system/
sudo cp /opt/india-legal-ai/app/deploy/env.deploy.example /opt/india-legal-ai/env.deploy
# edit paths in env.deploy
sudo chmod 640 /opt/india-legal-ai/env.deploy
sudo chown root:www-data /opt/india-legal-ai/env.deploy

sudo systemctl daemon-reload
sudo systemctl enable --now india-legal-ai
sudo systemctl status india-legal-ai
journalctl -u india-legal-ai -f
```

Streamlit binds **only** to `127.0.0.1:8502` via `ExecStart` flags.

Health:

```bash
bash /opt/india-legal-ai/app/deploy/healthcheck.sh 8502
```

---

## Streamlit settings

Production flags (systemd) already set address/port/headless/fileWatcherType.
Optional file overlay: `deploy/streamlit.server.toml`.

Repo `.streamlit/config.toml` keeps theme + CSRF/CORS enabled for local use.
Do **not** disable XSRF without a demonstrated need.

Query length is capped in `legal_ai.demo.helpers` (`MAX_QUERY_CHARS = 500`).

---

## Reverse proxy (Caddy)

1. **Merge** the site block from `deploy/Caddyfile.example` into the VPS’s
   **existing** Caddyfile. Do not replace the full file — other production
   sites already share this host.
2. The documented hostname is `legal-ai.abhinavsikhwal.com` (not claimed live
   until HTTPS smoke passes).
3. Reload Caddy after merging.

Caddy’s `reverse_proxy` supports Streamlit WebSockets without extra plugins.

### DNS / HTTPS (Cloudflare)

Domain `abhinavsikhwal.com` is managed in Cloudflare.

**Option A — Caddy origin certificates**

- DNS `A`/`AAAA` for `legal-ai.abhinavsikhwal.com` → VPS public IP (set on the server; do not commit IPs here)
- Caddy obtains Let’s Encrypt certificates automatically

**Option B — Cloudflare proxy**

- DNS proxied (orange cloud) for `legal-ai.abhinavsikhwal.com`
- SSL/TLS mode **Full (strict)** once Caddy has a valid origin cert
- WebSockets enabled (Cloudflare default for most plans)

Do not publish private RFC1918 addresses in the repository.

---

## Public smoke test checklist

After HTTPS works:

- [ ] Public URL loads over HTTPS
- [ ] Search returns Act+Section evidence
- [ ] **Why this result?** expands
- [ ] Compare Retrievers runs Dense / BM25 / Hybrid
- [ ] Evaluation shows DEV and held-out from committed JSON
- [ ] Architecture renders; corpus counts show 14,146 indexed
- [ ] Narrow/mobile layout usable
- [ ] No held-out benchmark execution on load
- [ ] No LLM / Ollama required

After HTTPS smoke passes, public links should use:

`https://legal-ai.abhinavsikhwal.com`

(Already live; keep README and portfolio docs in sync if the hostname ever changes.)

---

## Private data policy

- Never commit `data/raw/**` or `data/vectorstore/**`
- Never add corpus bulk-download routes
- Public UI may show retrieved statutory **excerpts** only
- Errors must not include filesystem paths, env dumps, or stack traces

---

## Resource notes (approximate)

| Component | Rough footprint |
|-----------|-----------------|
| MiniLM embedder | ~90 MB weights + RAM |
| Chroma on disk | order of ~0.5–1+ GB for this corpus |
| BM25 in memory | built once from Chroma documents |
| Streamlit | modest; systemd `MemoryMax=3G` soft cap |

One long query is limited by `MAX_QUERY_CHARS`. This is a portfolio demo —
no auth/rate-limit SaaS layer by default.

---

## Offline sample (not the public full demo)

```bash
legal-ai demo
```

Uses fixtures only — distinct from the VPS full-corpus deployment.
