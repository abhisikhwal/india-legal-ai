"""
Pydantic request/response schemas for the Legal AI API.
"""
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, field_validator


class QueryRequest(BaseModel):
    """Request model for POST /query."""
    question: str = Field(..., description="Legal question in plain English")
    top_k: int = Field(
        default=5,
        ge=1,
        le=20,
        description="Number of statute sections to retrieve (1–20)",
    )

    @field_validator("question")
    @classmethod
    def question_must_not_be_blank(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("question must not be blank")
        return v.strip()


class StatuteResult(BaseModel):
    """A single retrieved statute section."""
    code: str    = Field(..., description="Act code, e.g. ipc_1860")
    section: str = Field(..., description="Section number")
    title: str   = Field("", description="Section title")
    text: str    = Field(..., description="Section text")
    source: str  = Field(..., description="'semantic' or 'keyword'")
    score: Optional[float] = Field(None, description="Cosine similarity (0..1)")


class QueryResponse(BaseModel):
    """Response model for POST /query."""
    success: bool              = Field(..., description="Whether retrieval succeeded")
    intent: str                = Field(..., description="Classified query intent")
    topic: str                 = Field("", description="Extracted topic")
    query: str                 = Field(..., description="Original query text")
    results: List[Dict[str, Any]] = Field(..., description="Retrieved statute sections")
    total_results: int         = Field(..., description="Number of results returned")
    error: Optional[str]       = Field(None, description="Error detail if unsuccessful")


class HealthResponse(BaseModel):
    """Response model for GET /health."""
    status: str  = Field(..., description="'healthy'")
    version: str = Field(..., description="API version")
    vectorstore_available: bool = Field(..., description="Whether ChromaDB index is loaded")


class IntentsResponse(BaseModel):
    """Response model for GET /intents."""
    intents: List[str]              = Field(..., description="Active intent names")
    descriptions: Dict[str, str]    = Field(..., description="Intent → description")
    count: int                      = Field(..., description="Number of active intents")


class InfoResponse(BaseModel):
    """Response model for GET /info."""
    corpus_documents: int      = Field(..., description="Source PDFs in corpus")
    indexed_chunks: int        = Field(..., description="Chunks in vectorstore")
    embedding_model: str       = Field(..., description="Embedding model name")
    distance_metric: str       = Field(..., description="ChromaDB distance metric")
    max_cosine_distance: float = Field(..., description="Retrieval threshold")
    vectorstore_available: bool = Field(..., description="Index loaded")
