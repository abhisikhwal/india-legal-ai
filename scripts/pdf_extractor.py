# scripts/pdf_extractor.py

import os
from PyPDF2 import PdfReader

def extract_text_from_pdf(pdf_path):
    """Extract text from a single PDF file."""
    reader = PdfReader(pdf_path)
    text = ""
    for page in reader.pages:
        page_text = page.extract_text()
        if page_text:
            text += page_text + "\n\n"
    return text

def extract_from_folder(folder_path, output_folder="extracted_texts"):
    """Recursively extract text from all PDFs in a folder and save them as .txt files."""
    if not os.path.exists(output_folder):
        os.makedirs(output_folder)

    for root, _, files in os.walk(folder_path):
        for filename in files:
            if filename.endswith(".pdf"):
                pdf_path = os.path.join(root, filename)
                print(f"📄 Extracting: {pdf_path}")
                text = extract_text_from_pdf(pdf_path)

                # Create a unique output filename to avoid collisions
                rel_path = os.path.relpath(root, folder_path).replace("\\", "_").replace("/", "_")
                base_name = os.path.splitext(filename)[0]
                output_filename = f"{rel_path}_{base_name}.txt" if rel_path != "." else f"{base_name}.txt"

                output_path = os.path.join(output_folder, output_filename)
                with open(output_path, "w", encoding="utf-8") as f:
                    f.write(text)

    print(f"\n✅ Done! Extracted files are saved in '{output_folder}'.")

if __name__ == "__main__":
    # Point this to your root PDF folder
    input_folder = "data/raw"
    extract_from_folder(input_folder)
