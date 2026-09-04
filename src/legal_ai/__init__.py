"""
legal_ai — India Legal AI Retrieval-Augmented Generation system.

Canonical package (Phase 2B).  Importable as ``legal_ai`` after:

    pip install -e .                    # core
    pip install -e ".[dev]"             # + test tools
    pip install -e ".[generation]"      # + Ollama / OpenAI generation

Quick usage::

    from legal_ai.retrieval.engine import retrieve_statutes
    from legal_ai.intents.classifier import parse_intent
"""

__version__ = "0.2.0"
__author__ = "Abhinav Sikhwal"
