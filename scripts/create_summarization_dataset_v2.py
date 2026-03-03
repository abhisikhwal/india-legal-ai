# scripts/create_summarization_dataset_v2.py

import json
import os
import openai
from tqdm import tqdm
from app.backend.statutes import load_vectorstore
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# ─── Configurations ─────────────────────────────────────────────────────────
BATCH_SIZE = 500
SAVE_EVERY = 100
OUTPUT_DIR = "data"
OUTPUT_FILE = "summarization_dataset_batch.json"
openai.api_key = os.getenv("OPENAI_API_KEY")

# ─── Setup ───────────────────────────────────────────────────────────────────
vs = load_vectorstore()

# ─── Retrieval ───────────────────────────────────────────────────────────────
print(f"🔍 Fetching {BATCH_SIZE} random chunks from vectorstore...")

results = vs.query(
    query_texts=["a"], 
    n_results=BATCH_SIZE,
    include=["metadatas", "documents"]
)

docs = results["documents"][0]

print(f"✅ Retrieved {len(docs)} documents.")

# ─── Summarization ────────────────────────────────────────────────────────────
summarization_data = []

if not os.path.exists(OUTPUT_DIR):
    os.makedirs(OUTPUT_DIR)

output_path = os.path.join(OUTPUT_DIR, OUTPUT_FILE)

for idx, doc in enumerate(tqdm(docs, desc="Summarizing documents")):
    try:
        prompt = f"Summarize this legal section in simple terms for better understanding:\n\n{doc}"
        response = openai.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.4,
        )
        summary = response.choices[0].message.content

        summarization_data.append({
            "input": doc,
            "summary": summary
        })

        if (idx + 1) % SAVE_EVERY == 0:
            with open(output_path, "w", encoding="utf-8") as f:
                json.dump(summarization_data, f, indent=2, ensure_ascii=False)
            print(f"💾 Saved {len(summarization_data)} samples so far.")

    except Exception as e:
        print(f"⚠️ Error at document {idx}: {e}")

# Final Save
with open(output_path, "w", encoding="utf-8") as f:
    json.dump(summarization_data, f, indent=2, ensure_ascii=False)

print(f"🏁 Done! Final summarization dataset saved at: {output_path}")
