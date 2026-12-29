from pydantic import BaseModel, ConfigDict, EmailStr, field_validator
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
    force_top_k: bool = False

class SourceChunk(BaseModel):
    text: str           # The exact chunk text used
    page_number: int    # Page it came from
    document: str       # Document name

class DebugChunk(BaseModel):
    chunk_index: int
    filename: str
    page_number: int
    text: str
    distance: Optional[float] = None

class DebugConfig(BaseModel):
    chunk_size: int
    chunk_overlap: int
    embedding_model: str
    primary_model: str
    temperature: float
    metadata_fallback: bool = False

class ChatDebug(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    retrieval_mode: str
    k: int
    retrieved_chunks: List[DebugChunk]
    selected_chunk_index: Optional[int] = None
    model_used: Optional[str] = None
    fallback_used: bool = False
    prompt_tokens: Optional[int] = None
    completion_tokens: Optional[int] = None
    retrieval_ms: float
    llm_ms: float
    total_ms: float
    config: DebugConfig

class ChatResponse(BaseModel):
    answer: str
    sources: List[SourceChunk]  # Source transparency data
    debug: Optional[ChatDebug] = None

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
