"""
Four-stage retrieval chain for India Legal AI.

Canonical implementation (Phase 2B); app/backend/chain_retrieval.py delegates here.

Performs four targeted, independently augmented sub-queries to build a structured
legal-info response:
  1. Definition    — what does this term mean in law?
  2. Punishment    — what are the penalties?
  3. Procedure     — how is this investigated / tried?
  4. Safeguards    — what are the exceptions or defences?

Note: each hop is an independent query augmentation, not chained reasoning over
previous results.  The correct description is "structured multi-query retrieval"
or "four-stage retrieval chain".
"""
from __future__ import annotations

import pandas as pd

from legal_ai.retrieval.engine import retrieve_statutes


def chain_retrieve_legal_info(question: str, top_k: int = 5) -> dict:
    """
    Perform structured multi-query retrieval over four legal dimensions.

    Args:
        question: Plain-language legal question.
        top_k:    Number of results per hop.

    Returns:
        Dict with keys: definition, punishment, procedure, safeguards.
        Each value is a list of result dicts (may be empty).
        Schema of each dict matches ``retrieve_statutes`` output rows:
          code, section, title, text, source, score.
    """
    result: dict[str, list] = {
        "definition": [],
        "punishment": [],
        "procedure":  [],
        "safeguards": [],
    }

    def safe_retrieve(query: str, fallback_query: str | None = None) -> list:
        try:
            df = retrieve_statutes(query, top_k=top_k)
            if isinstance(df, pd.DataFrame) and not df.empty:
                return df.to_dict(orient="records")
            if fallback_query:
                df2 = retrieve_statutes(fallback_query, top_k=top_k)
                if isinstance(df2, pd.DataFrame) and not df2.empty:
                    return df2.to_dict(orient="records")
        except Exception:
            pass
        return []

    result["definition"] = safe_retrieve(
        f"{question} definition",
        fallback_query=question,
    )
    result["punishment"] = safe_retrieve(
        f"{question} punishment OR penalty OR offence",
        fallback_query=question,
    )
    result["procedure"] = safe_retrieve(
        f"{question} procedure OR complaint OR trial OR investigation",
        fallback_query=question,
    )
    result["safeguards"] = safe_retrieve(
        f"{question} safeguard OR exception OR defence",
        fallback_query=question,
    )

    return result
