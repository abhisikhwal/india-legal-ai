"""Ingestion subpackage — PDF chunking and vectorstore management."""
from .chunker import chunk_pdf, clean_text, clean_title, detect_doc_type, SECTION_RE
from .indexer import build_vectorstore, load_vectorstore, load_chunks

__all__ = [
    "chunk_pdf", "clean_text", "clean_title", "detect_doc_type", "SECTION_RE",
    "build_vectorstore", "load_vectorstore", "load_chunks",
]
