"""Retrieval subpackage — dense, BM25, and hybrid RRF search."""
from .engine import retrieve_statutes, fallback_keyword_search, answer, MAX_COSINE_DISTANCE

__all__ = ["retrieve_statutes", "fallback_keyword_search", "answer", "MAX_COSINE_DISTANCE"]
