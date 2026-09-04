"""
scripts/run_query.py — interactive query runner using the canonical generation layer.

Requires [generation] extras:
    pip install -e ".[generation]"
    (and a running Ollama server with the mistral model)

Usage:
    python scripts/run_query.py
"""

import sys
from pathlib import Path

# Ensure project root is importable when running as a plain script
ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from legal_ai.generation.handler import ask_with_context

# Example query
query = "What are the duties of directors under the Companies Act?"
answer = ask_with_context(query)
print("\n Answer:\n", answer)
