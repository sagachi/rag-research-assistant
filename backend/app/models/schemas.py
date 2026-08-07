from pydantic import BaseModel, EmailStr, field_validator
from datetime import datetime
from typing import Optional, List

# ----------------------------
# Document Schemas
# These define what data looks like going IN and OUT of the API
# ----------------------------

class DocumentBase(BaseModel):
    filename: str
    file_path: str

class DocumentCreate(DocumentBase):
    pass

class DocumentResponse(DocumentBase):
    id: int
    chunk_count: int
    upload_date: datetime

    class Config:
        from_attributes = True


# ----------------------------
# Chat Message Schemas
# ----------------------------

class ChatMessageBase(BaseModel):
    role: str
    content: str

class ChatMessageCreate(ChatMessageBase):
    document_id: int

class ChatMessageResponse(ChatMessageBase):
    id: int
    document_id: int
    created_at: datetime

    class Config:
        from_attributes = True


# ----------------------------
# Chat Request/Response
# What the frontend sends and receives when asking a question
# ----------------------------

class ChatRequest(BaseModel):
    document_id: int
    question: str

class SourceChunk(BaseModel):
    text: str           # The exact chunk text used
    page_number: int    # Page it came from
    document: str       # Document name

class ChatResponse(BaseModel):
    answer: str
    sources: List[SourceChunk]  # Source transparency data

# ----------------------------
# Auth Schemas
# ----------------------------

class UserCreate(BaseModel):
    email: EmailStr
    password: str

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        if len(value) < 8:
            raise ValueError("Password must be at least 8 characters long")
        if len(value) > 72:
            raise ValueError("Password must be at most 72 characters long")
        if not value.strip():
            raise ValueError("Password cannot be blank or only whitespace")
        return value

class UserResponse(BaseModel):
    id: int
    email: EmailStr
    created_at: datetime

    class Config:
        from_attributes = True

class LoginRequest(BaseModel):
    email: EmailStr
    password: str