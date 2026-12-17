import json
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.models import (
    RAGFeedback,
    RAGInteraction,
    User,
    get_db,
)
from app.core.security import get_current_user
from app.schemas.rag_schemas import (
    RAGFeedbackRequest,
    RAGFeedbackResponse,
    IngestionStatusResponse,
    RAGQueryRequest,
    RAGQueryResponse,
)
from app.services.rag_services import (
    ingest_documents_from_directory,
    query_rag_pipeline,
)

rag_router = APIRouter(prefix="/rag", tags=["RAG Assistant"])


@rag_router.post(
    "/ingest",
    response_model=IngestionStatusResponse,
    status_code=status.HTTP_200_OK,
)
def ingest_financial_documents(
    current_user: User = Depends(get_current_user),
):
    chunks_ingested = ingest_documents_from_directory()
    return {"chunks_ingested": chunks_ingested}


@rag_router.post(
    "/query",
    response_model=RAGQueryResponse,
    status_code=status.HTTP_200_OK,
)
def query_financial_rag(
    request: RAGQueryRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        result = query_rag_pipeline(
            query=request.query,
            ticker=request.ticker,
            top_k=request.top_k,
        )

        sources = [
            {
                "source": chunk["metadata"].get("source"),
                "ticker": chunk["metadata"].get("ticker"),
                "chunk_idx": chunk["metadata"].get("chunk_idx"),
            }
            for chunk in result.get("retrieved_context", [])
        ]

        interaction = RAGInteraction(
            user_id=current_user.id,
            query=result["query"],
            answer=result["answer"],
            status=result.get("status", "answered"),
            retrieved_sources=json.dumps(sources),
        )
        db.add(interaction)
        db.commit()
        db.refresh(interaction)

        result["response_id"] = interaction.id
        return result

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"RAG execution error: {exc}",
        )


@rag_router.post(
    "/feedback",
    response_model=RAGFeedbackResponse,
)
def submit_rag_feedback(
    request: RAGFeedbackRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    interaction = (
        db.query(RAGInteraction)
        .filter(
            RAGInteraction.id == request.response_id,
            RAGInteraction.user_id == current_user.id,
        )
        .first()
    )

    if not interaction:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Response not found.",
        )

    existing = (
        db.query(RAGFeedback)
        .filter(RAGFeedback.interaction_id == interaction.id)
        .first()
    )
    if existing:
        existing.rating = request.rating
        existing.reason = request.reason
    else:
        db.add(
            RAGFeedback(
                interaction_id=interaction.id,
                user_id=current_user.id,
                rating=request.rating,
                reason=request.reason,
            )
        )

    db.commit()
    return {
        "status": "saved",
        "interaction_id": interaction.id,
    }