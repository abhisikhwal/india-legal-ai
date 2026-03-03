# app/backend/query_handler.py

import os
from pathlib import Path
from ollama import Client
from chromadb import PersistentClient
from sentence_transformers import SentenceTransformer
import numpy as np

# Paths
VECTOR_DIR = Path("data/vectorstore/central")
SUMMARY_FILE = Path("data/processed/summaries.jsonl")

# Load Vectorstore
client = PersistentClient(path=str(VECTOR_DIR))
collection = client.get_collection("statutes")

# Embedding Model
embedder = SentenceTransformer("all-MiniLM-L6-v2")

# Load Ollama
ollama_client = Client(host="http://localhost:11434")

# Load Summaries into memory (optional speedup)
summary_lookup = {}
if SUMMARY_FILE.exists():
    with open(SUMMARY_FILE, "r", encoding="utf-8") as f:
        for line in f:
            import json
            record = json.loads(line)
            summary_lookup[record["id"]] = record

def ask_with_context(query, k=8, use_summaries=True):
    query_embedding = embedder.encode([query], convert_to_numpy=True)[0]

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=k,
        include=["documents", "metadatas"]
    )

    chunks = []
    for doc, meta, doc_id in zip(results["documents"][0], results["metadatas"][0], results["ids"][0]):
        if use_summaries and doc_id in summary_lookup:
            chunk = f"🔹 {summary_lookup[doc_id]['summary']} \n(Source: {meta.get('source_act')} — Sec. {meta.get('section_number')})"
        else:
            chunk = f"🔹 {doc} \n(Source: {meta.get('source_act')} — Sec. {meta.get('section_number')})"
        chunks.append(chunk)

    prompt = (
        "You are a legal assistant. Based on the legal text below, answer the user's question accurately.\n\n"
        "Relevant Legal Context:\n" +
        "\n\n".join(chunks) +
        f"\n\nUser's Question: {query}\n\nAnswer:"
    )

    response = ollama_client.chat(
        model="mistral",
        messages=[{"role": "user", "content": prompt}]
    )

    return response["message"]["content"]
