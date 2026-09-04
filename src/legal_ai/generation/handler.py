"""
Optional LLM generation layer — Ollama / Mistral integration.

Requires the [generation] extras:
    pip install -e ".[generation]"

This module is NOT imported by any core pipeline path.
Import it only when LLM generation is explicitly requested.
"""
import json
import os
from pathlib import Path
from typing import Optional

from legal_ai.config import OLLAMA_MODEL, OLLAMA_HOST, GENERATION_ENABLED


# Summary lookup — loaded once, keyed by chunk id
_SUMMARY_LOOKUP: Optional[dict] = None

_SUMMARY_FILE = (
    Path(__file__).resolve().parents[4]   # project root
    / "data" / "processed" / "central" / "summaries.jsonl"
)


def _get_summary_lookup() -> dict:
    global _SUMMARY_LOOKUP
    if _SUMMARY_LOOKUP is None:
        _SUMMARY_LOOKUP = {}
        if _SUMMARY_FILE.exists():
            with open(_SUMMARY_FILE, "r", encoding="utf-8") as f:
                for line in f:
                    record = json.loads(line)
                    if record.get("id"):
                        _SUMMARY_LOOKUP[record["id"]] = record
    return _SUMMARY_LOOKUP


def _get_ollama_client():
    try:
        from ollama import Client  # optional dependency
        return Client(host=OLLAMA_HOST)
    except ImportError:
        raise ImportError(
            "Ollama client not installed.  "
            "Install with:  pip install -e '[generation]'"
        )


def ask_with_context(
    query: str,
    k: int = 8,
    use_summaries: bool = True,
) -> str:
    """
    Retrieve top-k statute chunks then generate a grounded answer using Ollama.

    Raises ImportError if ollama package is not installed.
    """
    if not GENERATION_ENABLED:
        raise RuntimeError(
            "Generation is disabled.  Set LEGAL_AI_GENERATION_ENABLED=true "
            "or install the [generation] extras."
        )

    from legal_ai.retrieval.engine import retrieve_statutes

    results_df = retrieve_statutes(query, top_k=k)
    if results_df is None or results_df.empty:
        return "No relevant statute sections found."

    summary_lookup = _get_summary_lookup() if use_summaries else {}
    ollama_client  = _get_ollama_client()

    context_blocks = []
    for _, row in results_df.iterrows():
        row_id = row.get("id", "")
        text   = (summary_lookup.get(row_id, {}).get("summary")
                  if (use_summaries and row_id in summary_lookup)
                  else row.get("text", ""))
        source = f"{row.get('code', '?').upper()} — Sec. {row.get('section', '?')}"
        context_blocks.append(f"[{source}]\n{text}")

    prompt = (
        "You are a precise legal assistant for Indian law. "
        "Answer the question using only the legal context below. "
        "Cite the act and section number in your answer.\n\n"
        "Legal Context:\n"
        + "\n\n".join(context_blocks)
        + f"\n\nQuestion: {query}\n\nAnswer:"
    )

    response = ollama_client.chat(
        model=OLLAMA_MODEL,
        messages=[{"role": "user", "content": prompt}],
    )
    return response["message"]["content"]
