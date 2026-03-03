import os
import re
import json
from pathlib import Path
from PyPDF2 import PdfReader
from tqdm import tqdm

# ─── FOLDER CONFIG ───────────────────────────────────────────────────────────

RAW_DIR = Path("data/raw/central")  # Change for state/international as needed
OUTPUT_DIR = Path("data/processed/central")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# ─── REGEX PATTERNS ──────────────────────────────────────────────────────────

SECTION_RE = re.compile(r'^\s*(Section\s+)?(\d+[A-Za-z\-]*)[\.:]?\s*(.*)', re.I)
CHAPTER_RE = re.compile(r'^\s*Chapter\s+([IVXLCDM]+)[\.:]?\s*(.*)', re.I)

# ─── HELPERS ─────────────────────────────────────────────────────────────────

def clean_text(text):
    return re.sub(r'\s+', ' ', text).strip()

def guess_ministry_from_act(act_name):
    mapping = {
        "Companies": "Ministry of Corporate Affairs",
        "Criminal": "Ministry of Home Affairs",
        "Finance": "Ministry of Finance",
        "Environment": "Ministry of Environment",
        "Health": "Ministry of Health and Family Welfare",
    }
    for keyword, ministry in mapping.items():
        if keyword.lower() in act_name.lower():
            return ministry
    return "Unknown Ministry"

def detect_doc_type(filename):
    name = filename.lower()
    if "notification" in name:
        return "notification"
    if "rules" in name:
        return "rule"
    if "circular" in name or "order" in name:
        return "circular"
    return "act"

# ─── CORE EXTRACTOR ──────────────────────────────────────────────────────────

def extract_pdf(pdf_path):
    reader = PdfReader(pdf_path)
    act_name = pdf_path.stem.replace("_", " ").title()
    year_match = re.search(r'\b(18|19|20|21)\d{2}\b', act_name)
    year = year_match.group(0) if year_match else "Unknown"

    chunks = []
    current_section = None
    current_chapter = None
    current_text = ""
    page_number = 0

    for page in reader.pages:
        page_number += 1
        text = page.extract_text()
        if not text:
            continue

        lines = text.splitlines()
        for line in lines:
            chapter_match = CHAPTER_RE.match(line)
            section_match = SECTION_RE.match(line)

            if chapter_match:
                current_chapter = chapter_match.group(2)

            elif section_match:
                if current_section:
                    chunks.append({
                        "text": clean_text(current_text),
                        "metadata": {
                            "source_act": act_name,
                            "year": year,
                            "jurisdiction": "Central",
                            "chapter": current_chapter,
                            "section_number": current_section,
                            "ministry": guess_ministry_from_act(act_name),
                            "doc_type": detect_doc_type(pdf_path.name),
                            "page_number": page_number,
                            "source_file": pdf_path.name,
                        }
                    })
                current_section = section_match.group(2)
                current_text = section_match.group(3) or ""
            else:
                if current_section:
                    current_text += " " + line.strip()

    # Save final chunk
    if current_section and current_text.strip():
        chunks.append({
            "text": clean_text(current_text),
            "metadata": {
                "source_act": act_name,
                "year": year,
                "jurisdiction": "Central",
                "chapter": current_chapter,
                "section_number": current_section,
                "ministry": guess_ministry_from_act(act_name),
                "doc_type": detect_doc_type(pdf_path.name),
                "page_number": page_number,
                "source_file": pdf_path.name,
            }
        })

    return chunks

# ─── MAIN RUNNER ─────────────────────────────────────────────────────────────

def extract_all_pdfs():
    pdf_files = list(RAW_DIR.glob("*.pdf"))
    all_chunks = []

    for pdf_path in tqdm(pdf_files, desc="Extracting PDFs"):
        chunks = extract_pdf(pdf_path)
        all_chunks.extend(chunks)

    output_file = OUTPUT_DIR / "extracted_chunks.jsonl"
    with open(output_file, "w", encoding="utf-8") as f:
        for chunk in all_chunks:
            json.dump(chunk, f, ensure_ascii=False)
            f.write("\n")

    print(f"✅ Extraction complete! Saved {len(all_chunks)} chunks to {output_file}")

# ─── ENTRY POINT ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    extract_all_pdfs()
