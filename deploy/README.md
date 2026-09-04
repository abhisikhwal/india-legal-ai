# India Legal AI — VPS deployment pack

Templates for a private Linux VPS + Caddy reverse proxy.

Intended public hostname (documented only — not claimed live until verified):

`legal-ai.abhinavsikhwal.com`

| File | Purpose |
|------|---------|
| `india-legal-ai.service` | systemd unit (localhost-only Streamlit) |
| `Caddyfile.example` | site block to **merge** into existing Caddyfile |
| `streamlit.server.toml` | Optional Streamlit server overrides |
| `env.deploy.example` | Safe env placeholders (copy to `/opt/india-legal-ai/env.deploy`, never commit) |
| `validate_runtime.py` | Pre-public smoke: frozen config + hybrid query |
| `healthcheck.sh` | Lightweight process + localhost HTTP check |

Full procedure: [docs/deployment.md](../docs/deployment.md)
