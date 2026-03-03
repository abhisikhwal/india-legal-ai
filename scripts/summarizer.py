# scripts/summarizer.py

import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parents[1]))  # ✅ Add sys.path FIRST

import os
import json
from tqdm import tqdm
from app.backend.statutes import load_vectorstore
from ollama import Client

# Paths
SUMMARY_DIR = "data/summaries"
os.makedirs(SUMMARY_DIR, exist_ok=True)

# Load vectorstore
vectorstore = load_vectorstore()
all_docs = vectorstore.get(ids=None, include=["documents", "metadatas"])

# Load already summarized IDs
existing_summaries = set()
summary_file = Path(SUMMARY_DIR) / "summaries.jsonl"
if summary_file.exists():
    with open(summary_file, "r", encoding="utf-8") as f:
        for line in f:
            record = json.loads(line)
            existing_summaries.add(record["id"])

# Setup Ollama
ollama_client = Client(host="http://localhost:11434")  # ✅ Ollama must be running locally

# Summarization function
def summarize(text):
    prompt = f"Summarize the following Indian legal text chunk in simple language:\n\n{text}\n\nSummary:"
    response = ollama_client.chat(
        model="mistral",
        messages=[{"role": "user", "content": prompt}]
    )
    return response['message']['content']

# Summarize and save
with open(summary_file, "a", encoding="utf-8") as f:
    for doc, meta, doc_id in tqdm(zip(all_docs["documents"], all_docs["metadatas"], all_docs["ids"]), total=len(all_docs["documents"]), desc="Summarizing chunks"):
        if doc_id in existing_summaries:
            continue  # Skip already summarized
        
        try:
            summary = summarize(doc)
            record = {
                "id": doc_id,
                "summary": summary,
                "metadata": meta
            }
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
        except Exception as e:
            print(f"⚠️ Error summarizing {doc_id}: {e}")

print(f"✅ Summarization complete. Summaries saved to {summary_file}")
