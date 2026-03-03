import os
import json
from tqdm import tqdm
from ollama import Client

INPUT_PATH = "data/processed/central/extracted_chunks.jsonl"
OUTPUT_PATH = "data/processed/central/summaries.jsonl"

# Ensure output directory exists
os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)

# Load extracted chunks
with open(INPUT_PATH, "r", encoding="utf-8") as f:
    chunks = [json.loads(line) for line in f]

# Setup Ollama client
ollama_client = Client(host="http://localhost:11434")

# Summarization function
def summarize(text):
    prompt = f"Summarize this Indian legal text in simple terms for lawyers and citizens:\n\n{text}\n\nSummary:"
    response = ollama_client.chat(
        model="mistral",
        messages=[{"role": "user", "content": prompt}]
    )
    return response["message"]["content"]

# Start summarizing from scratch
with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
    for chunk in tqdm(chunks, desc="🔍 Summarizing enriched chunks"):
        try:
            summary = summarize(chunk["text"])
            result = {
                "id": chunk.get("id", ""),  # Optional
                "summary": summary,
                "metadata": chunk.get("metadata", {})
            }
            f.write(json.dumps(result, ensure_ascii=False) + "\n")
        except Exception as e:
            print(f"⚠️ Error summarizing: {e}")
