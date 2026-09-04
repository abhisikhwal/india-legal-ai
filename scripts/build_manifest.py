"""
build_manifest.py — Corpus Manifest Generator & Auditor
=========================================================
Scans data/raw/central/, computes SHA256 for every PDF, attempts to extract
act name and year from the first page, and writes corpus_manifest.csv.

Also detects:
  - Exact duplicate files (same SHA256)
  - Duplicate normalised titles
  - Missing metadata
  - Scanned / non-text PDFs

Usage (from project root):
    python scripts/build_manifest.py

To audit an existing manifest without regenerating:
    python scripts/build_manifest.py --audit-only

Output:
    data/corpus_manifest.csv
"""

import argparse
import csv
import hashlib
import re
import sys
from collections import defaultdict
from pathlib import Path

try:
    import fitz  # PyMuPDF
    HAS_PYMUPDF = True
except ImportError:
    HAS_PYMUPDF = False
    print("⚠  PyMuPDF not installed — act_name/year extraction will be skipped.")

ROOT      = Path(__file__).resolve().parents[1]
RAW_DIR   = ROOT / "data" / "raw" / "central"
MANIFEST  = ROOT / "data" / "corpus_manifest.csv"

CSV_FIELDS = [
    "document_id", "filename", "act_name", "year",
    "jurisdiction", "document_type", "sha256", "size_kb",
    "status", "source_url", "notes",
]

# ─── Known overrides (hand-curated) ──────────────────────────────────────────
# Maps filename → (act_name, year, document_type, status, notes)
# Use for scanned PDFs or files whose first-page text is unreliable.

KNOWN_OVERRIDES: dict = {
    "ArbitrationandConciliation_2016.pdf": (
        "Arbitration and Conciliation (Amendment) Act",
        2016, "amendment", "SCANNED_NO_TEXT",
        "Image/scanned PDF — no extractable text; produces 0 chunks",
    ),
}

# ─── Helpers ─────────────────────────────────────────────────────────────────


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(65536), b""):
            h.update(block)
    return h.hexdigest().upper()


def normalize_title(title: str) -> str:
    """
    Lower-case, strip articles and punctuation, collapse whitespace.
    Used only for duplicate-title detection, not for display.
    """
    t = title.lower()
    t = re.sub(r'\b(the|a|an|of|and|or|for|in|to|at)\b', '', t)
    t = re.sub(r'[^a-z0-9\s]', ' ', t)
    t = re.sub(r'\s+', ' ', t).strip()
    return t


_ACT_TITLE_RE = re.compile(
    r'THE\s+(.+?ACT[^,\n]*(?:,\s*\d{4})?)',
    re.I,
)
_YEAR_RE = re.compile(r'\b(1[5-9]\d{2}|20[0-9]{2})\b')


def extract_metadata(pdf_path: Path):
    """
    Return (act_name, year, has_text) by reading the first 3 pages.
    Returns ('', None, False) if PyMuPDF is absent or no text found.
    """
    if not HAS_PYMUPDF:
        return "", None, False

    try:
        doc  = fitz.open(pdf_path)
        text = ""
        for page in doc[:3]:
            text += page.get_text()
            if len(text) > 1500:
                break
        text = text.strip()
        if not text:
            return "", None, False

        # Extract act name
        m_title = _ACT_TITLE_RE.search(text)
        act_name = m_title.group(0).strip() if m_title else ""
        act_name = re.sub(r'\s+', ' ', act_name)

        # Extract year (prefer 4-digit years in [1800..2030])
        years = [int(y) for y in _YEAR_RE.findall(text) if 1800 <= int(y) <= 2030]
        year  = min(years) if years else None

        return act_name, year, True
    except Exception:
        return "", None, False


def infer_year_from_filename(filename: str) -> int | None:
    m = _YEAR_RE.search(filename)
    if m:
        y = int(m.group(0))
        if 1800 <= y <= 2030:
            return y
    return None


def infer_doc_type(filename: str) -> str:
    name = filename.lower()
    if "amendment" in name:
        return "amendment"
    if "rules" in name:
        return "rules"
    if "notification" in name:
        return "notification"
    return "act"

# ─── Duplicate detection ──────────────────────────────────────────────────────


def detect_exact_duplicates(rows: list) -> list:
    """
    Return list of (canonical_filename, duplicate_filename) pairs
    where both files share the same SHA256.
    """
    seen: dict = {}          # sha256 → first filename
    dupes = []
    for row in rows:
        h = row["sha256"]
        fn = row["filename"]
        if h in seen:
            dupes.append((seen[h], fn))
        else:
            seen[h] = fn
    return dupes


def detect_normalized_title_duplicates(rows: list) -> list:
    """Return list of (filename_a, filename_b) with the same normalised title."""
    seen: dict = {}
    dupes = []
    for row in rows:
        name = row.get("act_name", "")
        if not name:
            continue
        norm = normalize_title(name)
        if norm in seen:
            dupes.append((seen[norm], row["filename"]))
        else:
            seen[norm] = row["filename"]
    return dupes

# ─── Main: build manifest ─────────────────────────────────────────────────────


def build_manifest(output_path: Path = MANIFEST) -> list:
    if not RAW_DIR.exists():
        print(f"❌ Raw corpus directory not found: {RAW_DIR}")
        sys.exit(1)

    pdfs = sorted(RAW_DIR.glob("*.pdf"))
    if not pdfs:
        print(f"❌ No PDF files found in {RAW_DIR}")
        sys.exit(1)

    print(f"[INFO] Scanning {len(pdfs)} PDF files in {RAW_DIR}")
    rows = []

    for doc_id, pdf in enumerate(pdfs, start=1):
        fn        = pdf.name
        size_kb   = round(pdf.stat().st_size / 1024, 1)
        sha256    = sha256_of(pdf)

        # Apply known overrides first
        if fn in KNOWN_OVERRIDES:
            act_name, year, doc_type, status, notes = KNOWN_OVERRIDES[fn]
        else:
            act_name, year, has_text = extract_metadata(pdf)
            doc_type = infer_doc_type(fn)
            status   = "VALID" if has_text else "UNCLEAR"
            notes    = "" if has_text else "No extractable text from PDF"
            if not year:
                year = infer_year_from_filename(fn)

        rows.append({
            "document_id":   doc_id,
            "filename":      fn,
            "act_name":      act_name,
            "year":          year or "",
            "jurisdiction":  "Indian Central",
            "document_type": doc_type,
            "sha256":        sha256,
            "size_kb":       size_kb,
            "status":        status,
            "source_url":    "",   # never fabricate URLs
            "notes":         notes,
        })

    # ── Audit duplicates ──────────────────────────────────────────────────────
    exact_dupes = detect_exact_duplicates(rows)
    if exact_dupes:
        print(f"\n⚠  EXACT DUPLICATES DETECTED ({len(exact_dupes)} pairs):")
        for canonical, dupe in exact_dupes:
            print(f"   {canonical}  ==  {dupe}")
            # Mark the duplicate in the manifest
            for row in rows:
                if row["filename"] == dupe:
                    row["status"] = "DUPLICATE"
                    row["notes"]  = f"Exact byte-for-byte duplicate of {canonical}"

    title_dupes = detect_normalized_title_duplicates(rows)
    if title_dupes:
        print(f"\n⚠  TITLE DUPLICATES DETECTED ({len(title_dupes)} pairs):")
        for a, b in title_dupes:
            print(f"   '{a}'  ≈  '{b}'")

    missing_meta = [r["filename"] for r in rows if not r["act_name"] or not r["year"]]
    if missing_meta:
        print(f"\n⚠  MISSING METADATA ({len(missing_meta)} files):")
        for fn in missing_meta:
            print(f"   {fn}")

    # ── Write CSV ─────────────────────────────────────────────────────────────
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_FIELDS)
        writer.writeheader()
        writer.writerows(rows)

    valid = sum(1 for r in rows if r["status"] == "VALID")
    duped = sum(1 for r in rows if r["status"] == "DUPLICATE")
    scanned = sum(1 for r in rows if r["status"] == "SCANNED_NO_TEXT")

    print(f"\n[OK] Manifest written to {output_path}")
    print(f"   Total files    : {len(rows)}")
    print(f"   VALID          : {valid}")
    print(f"   DUPLICATE      : {duped}")
    print(f"   SCANNED_NO_TEXT: {scanned}")
    print(f"   UNCLEAR        : {len(rows) - valid - duped - scanned}")

    years = [r["year"] for r in rows if r["year"] and r["status"] == "VALID"]
    if years:
        print(f"   Year range     : {min(years)} – {max(years)}")

    return rows


def audit_manifest(manifest_path: Path = MANIFEST):
    """Read an existing manifest and re-run duplicate/quality checks."""
    if not manifest_path.exists():
        print(f"❌ Manifest not found: {manifest_path}")
        sys.exit(1)

    rows = []
    with open(manifest_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    print(f"[INFO] Auditing {len(rows)} rows from {manifest_path}")

    exact_dupes = detect_exact_duplicates(rows)
    title_dupes = detect_normalized_title_duplicates(rows)
    missing     = [r["filename"] for r in rows if not r.get("act_name") or not r.get("year")]

    print(f"   Exact duplicates    : {len(exact_dupes)}")
    print(f"   Title duplicates    : {len(title_dupes)}")
    print(f"   Missing metadata    : {len(missing)}")

    if exact_dupes:
        print("\nExact duplicates:")
        for a, b in exact_dupes:
            print(f"   {a}  ==  {b}")
    if title_dupes:
        print("\nTitle duplicates:")
        for a, b in title_dupes:
            print(f"   {a}  ≈  {b}")
    if missing:
        print("\nMissing act_name or year:")
        for fn in missing:
            print(f"   {fn}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Corpus manifest generator and auditor")
    parser.add_argument("--audit-only", action="store_true",
                        help="Audit existing corpus_manifest.csv without regenerating")
    args = parser.parse_args()

    if args.audit_only:
        audit_manifest()
    else:
        build_manifest()
