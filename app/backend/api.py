# app/backend/api.py

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Any
import pandas as pd

from .rag_agent import answer

# ─── App Initialization ──────────────────────────────────────────────────────

app = FastAPI(
    title="Legal AI Assistant",
    description="Private API for legal RAG over Acts, Sections, Definitions, Punishments, and more.",
    version="0.1",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Request and Response Models ─────────────────────────────────────────────

class QueryRequest(BaseModel):
    question: str

class QueryResponse(BaseModel):
    success: bool
    results: List[Any]

# ─── API Endpoints ───────────────────────────────────────────────────────────

@app.get("/ping")
def ping():
    return {"message": "pong"}

@app.post("/query", response_model=QueryResponse)
def query_legal_ai(req: QueryRequest):
    try:
        df: pd.DataFrame = answer(req.question)
        records = df.to_dict(orient="records")
        return QueryResponse(success=True, results=records)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
