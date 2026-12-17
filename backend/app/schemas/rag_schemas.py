from typing import Literal
from pydantic import BaseModel, Field


class RAGQueryRequest(BaseModel):
    query: str = Field(..., min_length=3)
    ticker: str | None = None
    top_k: int = Field(default=4, ge=1, le=10)


class RetrievedContextChunk(BaseModel):
    content: str
    metadata: dict


class RAGCitation(BaseModel):
    id: str
    source: str
    ticker: str
    chunk_idx: int | None = None


class RAGQueryResponse(BaseModel):
    response_id: int | None = None
    query: str
    answer: str
    status: Literal[
        "answered",
        "clarification_needed",
        "insufficient_evidence",
    ] = "answered"
    clarification_question: str | None = None
    citations: list[RAGCitation] = []
    retrieved_context: list[RetrievedContextChunk] = []


class RAGFeedbackRequest(BaseModel):
    response_id: int = Field(..., gt=0)
    rating: Literal["helpful", "not_helpful"]
    reason: str | None = Field(default=None, max_length=500)


class RAGFeedbackResponse(BaseModel):
    status: str
    interaction_id: int


class IngestionStatusResponse(BaseModel):
    chunks_ingested: int = Field(..., ge=0)