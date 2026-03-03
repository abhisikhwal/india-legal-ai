import sys
from pathlib import Path

# Dynamically add the project root to PYTHONPATH
ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT_DIR))

from app.backend.query_handler import ask_with_context

# Example query
query = "What are the duties of directors under the Companies Act?"
answer = ask_with_context(query)
print("\n🧠 Answer:\n", answer)
