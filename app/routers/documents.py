from __future__ import annotations

import os
import uuid
from typing import List

from fastapi import APIRouter, Depends, Header, HTTPException, Request, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.auth import decode_access_token
from app.database import get_db
from app.dependencies import get_current_user
from app.models import Document, User
from app.schemas import DocumentResponse
from app.services.document_processor import chunk_text, extract_text, save_upload
from app.services.vector_store import add_document_chunks, delete_document_chunks

router = APIRouter(prefix="/documents", tags=["Documents"])

ALLOWED_TYPES = {"application/pdf": "pdf", "text/plain": "txt"}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB


def _build_file_url(request: Request, document_id: str, token: str) -> str:
    """Build the download URL for a document with token for browser access."""
    base = str(request.url_for("download_document", document_id=document_id))
    return f"{base}?token={token}"


def _doc_to_response(doc: Document, request: Request, token: str) -> dict:
    return {
        "id": doc.id,
        "filename": doc.filename,
        "file_type": doc.file_type,
        "file_url": _build_file_url(request, doc.id, token),
        "chunk_count": doc.chunk_count,
        "created_at": doc.created_at,
    }


@router.post("/upload", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    request: Request,
    file: UploadFile,
    access_token: str = Header(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    
    file_type = ALLOWED_TYPES.get(file.content_type)
    if not file_type:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type: {file.content_type}. Only PDF and TXT are allowed.",
        )

  
    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File size exceeds 10 MB limit.",
        )

    unique_name = f"{uuid.uuid4().hex}_{file.filename}"
    file_path = save_upload(content, unique_name)

    try:

        text = extract_text(file_path, file_type)
        if not text.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Could not extract text from document.",
            )
        chunks = chunk_text(text)

        doc = Document(
            filename=file.filename,
            file_type=file_type,
            file_path=file_path,
            chunk_count=len(chunks),
            owner_id=current_user.id,
        )
        db.add(doc)
        db.commit()
        db.refresh(doc)

        add_document_chunks(current_user.id, doc.id, chunks)

        return _doc_to_response(doc, request, access_token)
    except HTTPException:
        raise
    except Exception as e:

        if os.path.exists(file_path):
            os.remove(file_path)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process document: {str(e)}",
        )


@router.get("/", response_model=List[DocumentResponse])
def list_documents(
    request: Request,
    access_token: str = Header(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    docs = db.query(Document).filter(Document.owner_id == current_user.id).all()
    return [_doc_to_response(doc, request, access_token) for doc in docs]


@router.get("/{document_id}", response_model=DocumentResponse)
def get_document(
    document_id: str,
    request: Request,
    access_token: str = Header(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    doc = (
        db.query(Document)
        .filter(Document.id == document_id, Document.owner_id == current_user.id)
        .first()
    )
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    return _doc_to_response(doc, request, access_token)


@router.get("/{document_id}/download", name="download_document")
def download_document(
    document_id: str,
    token: str,
    db: Session = Depends(get_db),
):
    """Download the original uploaded file. Uses token as query param so URLs work in browsers."""
    payload = decode_access_token(token)
    if payload is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")
    user_id = payload.get("sub")
    if user_id is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

    doc = (
        db.query(Document)
        .filter(Document.id == document_id, Document.owner_id == user_id)
        .first()
    )
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    if not os.path.exists(doc.file_path):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found on disk")
    media_type = "application/pdf" if doc.file_type == "pdf" else "text/plain"
    return FileResponse(doc.file_path, filename=doc.filename, media_type=media_type)


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(
    document_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    doc = (
        db.query(Document)
        .filter(Document.id == document_id, Document.owner_id == current_user.id)
        .first()
    )
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")

    # Remove from vector store
    delete_document_chunks(current_user.id, doc.id)

    # Remove file
    if os.path.exists(doc.file_path):
        os.remove(doc.file_path)

    db.delete(doc)
    db.commit()
