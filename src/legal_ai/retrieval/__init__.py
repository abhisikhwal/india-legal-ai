"""Retrieval subpackage — semantic search and keyword fallback."""
from .engine import retrieve_statutes, fallback_keyword_search, answer, MAX_COSINE_DISTANCE

__all__ = ["retrieve_statutes", "fallback_keyword_search", "answer", "MAX_COSINE_DISTANCE"]
