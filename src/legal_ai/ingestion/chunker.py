"""
PDF chunking utilities for India Legal AI.

Canonical implementation; app/backend/statutes.py delegates here.

All heavy imports (fitz/PyMuPDF) are lazy so the module can be imported
without requiring PyMuPDF at import time.
"""
import re
import uuid
from pathlib import Path
from typing import List, Dict

from legal_ai.config import CORPUS_DIR

# ─── Regular Expressions ─────────────────────────────────────────────────────

SECTION_RE = re.compile(r'^\s*(Section\s+)?(\d+[A-Za-z\-]*)[\.:]?\s*(.*)', re.I)


# ─── Helper Functions ─────────────────────────────────────────────────────────

def detect_doc_type(pdf_path: Path) -> str:
    """Infer document type from filename stem."""
    name = pdf_path.stem.lower()
    if "notification" in name:
        return "notification"
    if "rules" in name:
        return "rule"
    if "circular" in name or "order" in name:
        return "circular"
    return "act"


def clean_text(text: str) -> str:
    """Collapse whitespace and strip."""
    return re.sub(r'\s+', ' ', text).strip()


def clean_title(raw_title: str, text: str) -> str:
    """Return the best available title, falling back to the first line of text."""
    raw_title = (raw_title or "").strip()
    if raw_title and len(raw_title) > 5:
        return raw_title
    first_line = text.strip().split("\n")[0]
    if len(first_line) > 5:
        return first_line.strip()
    return text.strip()[:50]


# ─── Chunking PDFs ────────────────────────────────────────────────────────────

def chunk_pdf(pdf_path: Path) -> List[Dict]:
    """
    Parse a single PDF into a list of section-level chunk dicts.

    Each chunk has keys: id, code, section, title, text, type.
    PyMuPDF (fitz) is imported lazily on first call.
    """
    import fitz  # lazy import (PyMuPDF)
    doc      = fitz.open(pdf_path)
    act_code = pdf_path.stem.lower()
    doc_type = detect_doc_type(pdf_path)
    chunks: List[Dict] = []

    if doc_type == "act":
        current_section: str | None = None
        current_title   = ""
        current_text    = ""

        for page in doc:
            text  = page.get_text()
            lines = text.splitlines()
            for line in lines:
                match = SECTION_RE.match(line)
                if match:
                    if current_section:
                        chunks.append({
                            "id":      str(uuid.uuid4()),
                            "code":    act_code,
                            "section": current_section,
                            "title":   clean_title(current_title, current_text),
                            "text":    clean_text(current_text),
                            "type":    "act",
                        })
                    current_section = match.group(2)
                    current_title   = match.group(3)
                    current_text    = ""
                else:
                    if current_section:
                        current_text += " " + line.strip()

        if current_section:
            chunks.append({
                "id":      str(uuid.uuid4()),
                "code":    act_code,
                "section": current_section,
                "title":   clean_title(current_title, current_text),
                "text":    clean_text(current_text),
                "type":    "act",
            })

    else:
        # Rules, Notifications, Circulars → page-wise chunks
        for i, page in enumerate(doc):
            text = page.get_text()
            if clean_text(text):
                chunks.append({
                    "id":      str(uuid.uuid4()),
                    "code":    act_code,
                    "section": f"page_{i + 1}",
                    "title":   clean_title("", text),
                    "text":    clean_text(text),
                    "type":    doc_type,
                })

    doc.close()
    return chunks
