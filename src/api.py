"""
FastAPI API Server for Legal AI RAG System

Provides REST API endpoints for legal document querying.
"""

import os
from typing import List, Dict, Any, Optional
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import uvicorn

from .legal_rag import LegalRAGSystem
from .query_processor import QueryProcessor


# Initialize FastAPI app
app = FastAPI(
    title="Legal AI RAG System",
    description="REST API for legal document processing and querying",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize RAG system
demo_mode = os.getenv("ENABLE_LLM_CALLS", "false").lower() != "true"
rag_system = LegalRAGSystem(demo_mode=demo_mode)
query_processor = QueryProcessor(rag_system)


# Pydantic models
class QueryRequest(BaseModel):
    """Request model for legal queries."""
    question: str = Field(..., description="The legal question to process")
    top_k: int = Field(default=5, ge=1, le=20, description="Number of top results to return")


class QueryResponse(BaseModel):
    """Response model for legal queries."""
    success: bool = Field(..., description="Whether the query was successful")
    intent: str = Field(..., description="Classified intent of the query")
    topic: str = Field(..., description="Extracted topic from the query")
    results: List[Dict[str, Any]] = Field(..., description="List of relevant legal sections")
    total_results: int = Field(..., description="Total number of results found")
    query: str = Field(..., description="Original query")
    error: Optional[str] = Field(None, description="Error message if unsuccessful")


class SystemInfoResponse(BaseModel):
    """Response model for system information."""
    mode: str = Field(..., description="System mode (demo/production)")
    acts: List[str] = Field(..., description="Available legal acts")
    total_sections: int = Field(..., description="Total number of sections")
    vector_size: int = Field(..., description="Vector store size")
    status: str = Field(..., description="System status")


class HealthResponse(BaseModel):
    """Response model for health check."""
    status: str = Field(..., description="System status")
    version: str = Field(..., description="API version")
    mode: str = Field(..., description="System mode")


# API Endpoints
@app.get("/", response_model=HealthResponse)
async def root():
    """Root endpoint with basic system information."""
    return HealthResponse(
        status="healthy",
        version="1.0.0",
        mode="demo" if demo_mode else "production"
    )


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    return HealthResponse(
        status="healthy",
        version="1.0.0",
        mode="demo" if demo_mode else "production"
    )


@app.get("/ping")
async def ping():
    """Simple ping endpoint."""
    return {"message": "pong"}


@app.get("/info", response_model=SystemInfoResponse)
async def get_system_info():
    """Get system information and statistics."""
    try:
        data_info = rag_system.get_data_info()
        return SystemInfoResponse(
            mode=data_info.get("mode", "unknown"),
            acts=data_info.get("acts", []),
            total_sections=data_info.get("total_sections", 0),
            vector_size=data_info.get("vector_size", 0),
            status=data_info.get("status", "unknown")
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting system info: {str(e)}")


@app.post("/query", response_model=QueryResponse)
async def query_legal_ai(request: QueryRequest):
    """
    Process a legal query and return relevant results.
    
    This endpoint accepts a legal question and returns structured results
    including relevant legal sections, intent classification, and metadata.
    """
    try:
        result = query_processor.process_query(request.question, top_k=request.top_k)
        
        return QueryResponse(
            success=result["success"],
            intent=result["intent"],
            topic=result["topic"],
            results=result["results"],
            total_results=result["total_results"],
            query=result["query"],
            error=result.get("error")
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing query: {str(e)}")


@app.get("/query", response_model=QueryResponse)
async def query_legal_ai_get(
    question: str = Query(..., description="The legal question to process"),
    top_k: int = Query(default=5, ge=1, le=20, description="Number of top results to return")
):
    """
    Process a legal query via GET request.
    
    This is a convenience endpoint for simple queries via GET requests.
    """
    try:
        result = query_processor.process_query(question, top_k=top_k)
        
        return QueryResponse(
            success=result["success"],
            intent=result["intent"],
            topic=result["topic"],
            results=result["results"],
            total_results=result["total_results"],
            query=result["query"],
            error=result.get("error")
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing query: {str(e)}")


@app.get("/acts")
async def get_available_acts():
    """Get list of available legal acts."""
    try:
        data_info = rag_system.get_data_info()
        return {
            "acts": data_info.get("acts", []),
            "total": len(data_info.get("acts", []))
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting acts: {str(e)}")


@app.get("/stats")
async def get_system_stats():
    """Get system performance statistics."""
    try:
        stats = rag_system.get_system_stats()
        return stats
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting stats: {str(e)}")


@app.get("/intents")
async def get_supported_intents():
    """Get list of supported query intents."""
    try:
        intents = rag_system.intent_classifier.get_supported_intents()
        intent_descriptions = {
            intent: rag_system.intent_classifier.get_intent_description(intent)
            for intent in intents
        }
        return {
            "intents": intents,
            "descriptions": intent_descriptions
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting intents: {str(e)}")


# Error handlers
@app.exception_handler(404)
async def not_found_handler(request, exc):
    """Handle 404 errors."""
    return {"error": "Endpoint not found", "status_code": 404}


@app.exception_handler(500)
async def internal_error_handler(request, exc):
    """Handle 500 errors."""
    return {"error": "Internal server error", "status_code": 500}


if __name__ == "__main__":
    # Run the server
    uvicorn.run(
        "api:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
