import re

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.core.limiter import limiter
from app.models.database import ChatMessage, Document, User, get_db
from app.models.schemas import ChatRequest, ChatResponse, SourceChunk
from app.services.embedder import embed_query
from app.services.llm import generate_answer
from app.services.vector_store import get_document_chunks, search_chunks


router = APIRouter(prefix="/chat", tags=["chat"])


def is_document_wide_question(question: str) -> bool:
    """Identify requests that need information from across the document."""
    broad_terms = (
        "all",
        "every",
        "entire",
        "complete",
        "list",
        "summarize the document",
        "summarize this document",
    )

    normalized_question = question.lower()

    return any(
        re.search(rf"\b{re.escape(term)}\b", normalized_question)
        for term in broad_terms
    )


@router.post("/", response_model=ChatResponse)
@limiter.limit("20/minute")
async def chat(
    request: Request,
    chat_request: ChatRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Answer a question using the user's selected document."""
    document = (
        db.query(Document)
        .filter(
            Document.id == chat_request.document_id,
            Document.user_id == current_user.id,
        )
        .first()
    )

    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    if is_document_wide_question(chat_request.question):
        relevant_chunks = get_document_chunks(chat_request.document_id)
    else:
        query_embedding = embed_query(chat_request.question)
        relevant_chunks = search_chunks(
            query_embedding=query_embedding,
            document_id=chat_request.document_id,
            n_results=3,
        )

    if not relevant_chunks:
        raise HTTPException(
            status_code=404,
            detail="No relevant content found in document",
        )

    try:
        result = await generate_answer(chat_request.question, relevant_chunks)
    except Exception as e:
        print(f"LLM generation failed: {e}")
        raise HTTPException(
            status_code=503,
            detail=(
                "The AI service is temporarily unavailable. "
                "Please try again shortly."
            ),
        )

    answer = result["answer"]
    source_passage = result["source_passage"]

    if answer == "NO_INFO_FOUND":
        answer = (
            "Sorry, no information found in the document for that question. "
            "Any other questions?"
        )
        sources = []
    else:
        # The model returns a 1-based passage number.
        chunk = relevant_chunks[source_passage - 1]

        sources = [
            SourceChunk(
                text=chunk["text"],
                page_number=chunk["page_number"],
                document=chunk["filename"],
            )
        ]

    db.add(
        ChatMessage(
            document_id=chat_request.document_id,
            role="user",
            content=chat_request.question,
        )
    )
    db.add(
        ChatMessage(
            document_id=chat_request.document_id,
            role="assistant",
            content=answer,
        )
    )
    db.commit()

    print(f"\nQuestion from {current_user.email}: {chat_request.question}")
    print(f"Retrieved {len(relevant_chunks)} passages")
    if sources:
        print(f"Selected source page: {sources[0].page_number}")
    print(f"\nAnswer: {answer[:200]}...")

    return ChatResponse(
        answer=answer,
        sources=sources,
    )