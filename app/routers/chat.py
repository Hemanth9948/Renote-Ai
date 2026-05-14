from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import ChatHistory, Document, User
from app.schemas import ChatHistoryResponse, ChatRequest, ChatResponse
from app.services.rag import PromptVariant, generate_answer
from app.services.vector_store import query_documents

router = APIRouter(prefix="/chat", tags=["Chat"])


@router.post("/", response_model=ChatResponse)
def ask_question(
    payload: ChatRequest,
    prompt: PromptVariant = Query("default"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    if payload.document_id:
        doc = (
            db.query(Document)
            .filter(Document.id == payload.document_id, Document.owner_id == current_user.id)
            .first()
        )
        if not doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found",
            )

    chunks = query_documents(
        user_id=current_user.id,
        query=payload.question,
        document_id=payload.document_id,
    )

    answer = generate_answer(payload.question, chunks, prompt_variant=prompt)

    history = ChatHistory(
        user_id=current_user.id,
        question=payload.question,
        answer=answer,
        source_documents="\n---\n".join(chunks[:3]),
    )
    db.add(history)
    db.commit()

    return ChatResponse(answer=answer, sources=chunks[:3])


@router.get("/history", response_model=List[ChatHistoryResponse])
def get_chat_history(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return (
        db.query(ChatHistory)
        .filter(ChatHistory.user_id == current_user.id)
        .order_by(ChatHistory.created_at.desc())
        .limit(50)
        .all()
    )
