#!/usr/bin/env bash
# Lightweight health check — does not run benchmarks.
# Usage: bash deploy/healthcheck.sh [port]

set -euo pipefail
PORT="${1:-8502}"
HOST="127.0.0.1"

if ! ss -ltn "sport = :${PORT}" | grep -q "${PORT}"; then
  echo "FAIL: nothing listening on ${HOST}:${PORT}"
  exit 1
fi

code="$(curl -s -o /dev/null -w '%{http_code}' --max-time 5 "http://${HOST}:${PORT}/" || true)"
if [[ "${code}" != "200" && "${code}" != "302" ]]; then
  echo "FAIL: HTTP ${code} from Streamlit"
  exit 1
fi

echo "OK: Streamlit responding on ${HOST}:${PORT} (HTTP ${code})"
exit 0
