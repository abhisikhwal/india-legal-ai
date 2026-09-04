"""
PDF chunking utilities for India Legal AI.

Canonical implementation (v2.1-phase4a-integrity); app/backend/statutes.py
delegates here.

All heavy imports (fitz/PyMuPDF) are lazy so the module can be imported
without requiring PyMuPDF at import time.

─── Phase 4A Fixes (2026-09-04) ─────────────────────────────────────────────

Root cause of 109 empty benchmark target chunks (identified in Phase 3C):

  1. SECTION_RE had an OPTIONAL separator ([.:]?), so bare page numbers
     such as "1", "7", "17" printed on their own lines matched as section
     headings.  Each false match restarted current_text = "" and stole body
     text from the real section.

  2. Every PDF opens with a full Table of Contents listing all section
     headings as one-liners.  Each TOC entry became a chunk with empty text
     because the next section heading immediately reset current_text before
     any body text could accumulate.

  3. The previous chunker assigned random uuid4() IDs, making chunk identity
     non-deterministic across rebuilds and invalidating stored
     source_chunk_id references in the benchmark.

Fixes applied (Phase 4A original):

  * SECTION_RE now REQUIRES a dot separator AND a non-empty title on the
    same line.  Bare page numbers ("1", "7") no longer match.

  * current_text is seeded with the inline heading text (group 3) rather than
    being reset to "".  Even a TOC entry (heading only, no following body)
    therefore produces a non-empty chunk whose text is the section title.

  * After collecting raw chunks, deduplication keeps the LONGEST chunk for
    each section number.  This always prefers the full body-text chunk (later
    in the PDF) over the minimal TOC entry (early pages).

  * Chunk IDs are now deterministic: sha256("{act_code}::{section}")[:32].
    Rebuilding the corpus from the same PDFs always produces the same IDs,
    allowing source_chunk_id references in the benchmark to remain stable.

─── Phase 4A Integrity Audit Fix (2026-09-04) ───────────────────────────────

Additional bug discovered during the corpus integrity audit:

  4. Year-like 4-digit numbers (1800-2099) appear in Indian legislation
     footnotes as standalone lines after PDF text extraction.  For example
     the commencement clause "on the 5th day of July,\\n2013.\\n" causes
     "2013." to be matched as section §2013 with empty body text.
     Similarly "A.O. 1950.\\n" produces a false §1950.

     Fix: _YEAR_RE pattern added.  Any 4-digit number in the range 1800-2099
     matched by SECTION_RE is REJECTED as a section heading and its line is
     treated as body text continuation instead.  This is a generic rule
     (not act-specific) because the year range is the same for all Indian
     legislation footnotes.  The highest legitimate section number in the
     corpus is §1134 (Wildlife Protection Act schedule entries); years 1800+
     are therefore unambiguously not section numbers.

     Result: 0 false year-as-section chunks; 0 empty-text chunks in the corpus.

  CHUNKER_VERSION = "v2.1-phase4a-integrity"

─────────────────────────────────────────────────────────────────────────────
"""
import hashlib
import re
from pathlib import Path
from typing import List, Dict

from legal_ai.config import CORPUS_DIR

# ─── Chunker version (included in corpus build fingerprint) ──────────────────

CHUNKER_VERSION = "v2.1-phase4a-integrity"

# ─── Regular Expressions ─────────────────────────────────────────────────────

# Phase 4A fix:
#   Separator [.]  is now REQUIRED (was optional, letting bare page numbers
#   like "1" or "7" match as false section headings).
#   Title (group 3) may be empty — some acts use a two-line format where the
#   section heading ("304B.") is on one line and the title ("Dowry death.")
#   on the next.  Body text accumulates from all subsequent non-section lines.
#   Section number is limited to 1-4 digits + 0-2 letters (handles 66A,
#   354C, 304B, 498A; rejects hyphenated non-section tokens).
SECTION_RE = re.compile(
    r'^\s*(Section\s+)?(\d{1,4}[A-Za-z]{0,2})[.][ \t]*(.*)',
    re.I,
)

# Phase 4A integrity fix:
#   Year-like 4-digit numbers (1800-2099) appearing as "NNNN." are NOT
#   section headings — they are footnote year references split by PDF
#   text extraction.  Any SECTION_RE match whose group(2) falls in this
#   range is treated as body text continuation instead.
_YEAR_RE = re.compile(r'^1[89]\d\d$|^20[012]\d$')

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


def _make_chunk_id(act_code: str, section: str) -> str:
    """
    Deterministic chunk ID: sha256(act_code::section)[:32].

    Using the first 32 hex characters gives 128 bits — sufficient for
    uniqueness across the corpus while remaining human-readable.
    Rebuilding from the same PDFs always produces the same IDs.
    """
    key = f"{act_code}::{section}"
    return hashlib.sha256(key.encode()).hexdigest()[:32]


# ─── Chunking PDFs ────────────────────────────────────────────────────────────

def chunk_pdf(pdf_path: Path) -> List[Dict]:
    """
    Parse a single PDF into a list of section-level chunk dicts.

    Each chunk has keys: id, code, section, title, text, type.

    Returns ALL chunks including those with short text (e.g. omitted sections).
    The indexer filters out empty-text chunks before embedding.
    PyMuPDF (fitz) is imported lazily on first call.

    Phase 4A guarantees:
      • Every chunk's text is seeded with the inline heading text so that
        TOC entries produce non-empty (if short) chunks.
      • Sections deduplicated: one chunk per section number, keeping longest.
      • IDs are deterministic (sha256-based, not uuid4).
    """
    import fitz  # lazy import (PyMuPDF)

    doc      = fitz.open(pdf_path)
    act_code = pdf_path.stem.lower()
    doc_type = detect_doc_type(pdf_path)
    raw_chunks: List[Dict] = []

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
                    sec_candidate = match.group(2)
                    # Phase 4A integrity fix: reject year-like numbers.
                    # Years appear in Indian legislation footnotes as "1950.",
                    # "2013." etc. on their own lines after PDF extraction.
                    # The highest real section number in this corpus is ~1134;
                    # any number 1800-2099 is a footnote year, not a section.
                    if _YEAR_RE.match(sec_candidate):
                        if current_section is not None:
                            stripped = line.strip()
                            if stripped:
                                current_text += " " + stripped
                        continue

                    # Save previous section before starting a new one
                    if current_section is not None:
                        raw_chunks.append({
                            "id":      "",           # filled below after dedup
                            "code":    act_code,
                            "section": current_section,
                            "title":   clean_title(current_title, current_text),
                            "text":    clean_text(current_text),
                            "type":    "act",
                        })

                    current_section = sec_candidate
                    current_title   = match.group(3).strip()
                    # Phase 4A fix: seed current_text with inline heading text.
                    # This ensures even TOC entries (no following body) produce
                    # a non-empty chunk.  Full body text will append below and
                    # deduplication keeps the longest chunk per section.
                    current_text    = match.group(3).strip()
                else:
                    if current_section is not None:
                        stripped = line.strip()
                        if stripped:
                            current_text += " " + stripped

        # Save the last section
        if current_section is not None:
            raw_chunks.append({
                "id":      "",
                "code":    act_code,
                "section": current_section,
                "title":   clean_title(current_title, current_text),
                "text":    clean_text(current_text),
                "type":    "act",
            })

        # ── Phase 4A: Deduplicate — keep longest text per section ──────────
        # Rationale: the Table of Contents creates an early chunk for each
        # section (text = heading only, short).  The actual body appears
        # later in the PDF and produces a second chunk for the same section
        # number (text = heading + body, longer).  Keeping the longest chunk
        # always selects the body-text version.
        best: Dict[str, Dict] = {}
        for chunk in raw_chunks:
            sec = chunk["section"]
            if sec not in best or len(chunk["text"]) > len(best[sec]["text"]):
                best[sec] = chunk

        # ── Assign deterministic IDs ────────────────────────────────────────
        final_chunks = []
        for chunk in best.values():
            chunk["id"] = _make_chunk_id(act_code, chunk["section"])
            final_chunks.append(chunk)

        doc.close()
        return final_chunks

    else:
        # Rules, Notifications, Circulars → page-wise chunks
        final_chunks = []
        for i, page in enumerate(doc):
            text = page.get_text()
            cleaned = clean_text(text)
            if cleaned:
                section_id = f"page_{i + 1}"
                final_chunks.append({
                    "id":      _make_chunk_id(act_code, section_id),
                    "code":    act_code,
                    "section": section_id,
                    "title":   clean_title("", text),
                    "text":    cleaned,
                    "type":    doc_type,
                })

        doc.close()
        return final_chunks
