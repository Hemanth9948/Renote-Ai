from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, EmailStr


# Auth
class UserRegister(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    id: str
    email: str
    created_at: datetime

    model_config = {"from_attributes": True}


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class LoginResponse(BaseModel):
    user_id: str
    access_token: str


# Documents
class DocumentResponse(BaseModel):
    id: str
    filename: str
    file_type: str
    file_url: str
    chunk_count: int
    created_at: datetime

    model_config = {"from_attributes": True}


# Chat
class ChatRequest(BaseModel):
    question: str
    document_id: Optional[str] = None


class ChatResponse(BaseModel):
    answer: str
    sources: List[str]


class ChatHistoryResponse(BaseModel):
    id: str
    question: str
    answer: str
    source_documents: str
    created_at: datetime

    model_config = {"from_attributes": True}
