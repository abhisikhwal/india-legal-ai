"""
Canonical FastAPI application for India Legal AI.

Consolidates app/backend/api.py (simple) and src/api.py (rich endpoints)
into one authoritative API.

Heavy resources (vectorstore, embedder) are NOT initialised at import time.
The retrieval engine uses lazy globals; first request triggers loading.

Endpoints:
    GET  /health
    GET  /ping        (backward compat)
    GET  /info
    GET  /intents
    POST /query       (primary — retrieval only, no LLM)
    GET  /stats       (index statistics)
"""
from contextlib import asynccontextmanager
from typing import Any, Dict

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from legal_ai.api.schemas import (
    HealthResponse,
    InfoResponse,
    IntentsResponse,
    QueryRequest,
    QueryResponse,
)
from legal_ai.config import (
    COLLECTION_NAME,
    EMBEDDING_MODEL,
    MAX_COSINE_DISTANCE,
)
from legal_ai.intents.classifier import INTENT_DESCRIPTIONS, SUPPORTED_INTENTS
from legal_ai.retrieval.engine import answer


# ─── App ─────────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(application: FastAPI):
    # Nothing to pre-load: retrieval engine is fully lazy.
    # If you want eager vectorstore loading on startup, do it here.
    yield


app = FastAPI(
    title="India Legal AI",
    description=(
        "Retrieval-Augmented Generation over Indian statutes. "
        "Returns cited, section-level results backed by 133 central government acts."
    ),
    version="0.2.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─── Helpers ──────────────────────────────────────────────────────────────────

def _vectorstore_available() -> bool:
    try:
        from legal_ai.retrieval.engine import _get_vectorstore
        _get_vectorstore()
        return True
    except Exception:
        return False


def _indexed_chunks() -> int:
    try:
        from legal_ai.retrieval.engine import _get_vectorstore
        return _get_vectorstore().count()
    except Exception:
        return 0


# ─── Endpoints ────────────────────────────────────────────────────────────────

@app.get("/health", response_model=HealthResponse, tags=["System"])
async def health():
    """Health check — confirms API is running and reports vectorstore status."""
    return HealthResponse(
        status="healthy",
        version="0.2.0",
        vectorstore_available=_vectorstore_available(),
    )


@app.get("/ping", tags=["System"])
async def ping():
    """Simple liveness probe (backward compatibility)."""
    return {"message": "pong"}


@app.get("/info", response_model=InfoResponse, tags=["System"])
async def info():
    """Return corpus and configuration metadata."""
    return InfoResponse(
        corpus_documents=133,
        indexed_chunks=_indexed_chunks(),
        embedding_model=EMBEDDING_MODEL,
        distance_metric="cosine",
        max_cosine_distance=MAX_COSINE_DISTANCE,
        vectorstore_available=_vectorstore_available(),
    )


@app.get("/intents", response_model=IntentsResponse, tags=["System"])
async def get_intents():
    """Return the list of active query intents with descriptions."""
    return IntentsResponse(
        intents=SUPPORTED_INTENTS,
        descriptions=INTENT_DESCRIPTIONS,
        count=len(SUPPORTED_INTENTS),
    )


@app.get("/stats", tags=["System"])
async def stats():
    """Return vectorstore statistics."""
    try:
        from legal_ai.retrieval.engine import _get_vectorstore
        from legal_ai.config import VECTOR_DIR
        import os

        col   = _get_vectorstore()
        count = col.count()
        size_bytes = sum(
            f.stat().st_size
            for f in VECTOR_DIR.rglob("*") if f.is_file()
        ) if VECTOR_DIR.exists() else 0
        return {
            "indexed_chunks": count,
            "collection": COLLECTION_NAME,
            "distance_metric": "cosine",
            "index_size_mb": round(size_bytes / 1_048_576, 2),
        }
    except Exception as e:
        return {"indexed_chunks": 0, "error": str(e)}


@app.post("/query", response_model=QueryResponse, tags=["Retrieval"])
async def query_endpoint(req: QueryRequest):
    """
    Retrieve statute sections relevant to a legal question.

    Validation:
    - question must not be blank (validated by schema)
    - top_k must be between 1 and 20 (validated by schema)

    Returns cosine-ranked statute sections; falls back to keyword search
    when no section passes the MAX_COSINE_DISTANCE threshold.
    """
    from legal_ai.intents.classifier import parse_intent

    try:
        intent, topic = parse_intent(req.question)
        results_df = answer(req.question)

        if results_df is None or results_df.empty:
            records: list[Dict[str, Any]] = []
        else:
            records = results_df.head(req.top_k).to_dict(orient="records")

        return QueryResponse(
            success=True,
            intent=intent,
            topic=topic,
            query=req.question,
            results=records,
            total_results=len(records),
        )

    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))
