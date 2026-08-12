from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from app.models.database import get_db, Document, ChatMessage, User
from app.models.schemas import ChatRequest, ChatResponse, SourceChunk
from app.services.embedder import embed_query
from app.services.vector_store import search_chunks
from app.services.llm import generate_answer
from app.core.dependencies import get_current_user
from app.core.limiter import limiter

router = APIRouter(prefix="/chat", tags=["chat"])

@router.post("/", response_model=ChatResponse)
@limiter.limit("20/minute")
async def chat(
    request: Request,
    chat_request: ChatRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)  
):
    """
    Main chat endpoint
    """
    document = (
        db.query(Document)
        .filter(Document.id == chat_request.document_id, Document.user_id == current_user.id) 
        .first()
    )
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    query_embedding = embed_query(chat_request.question)

    relevant_chunks = search_chunks(
        query_embedding=query_embedding,
        document_id=chat_request.document_id,
        n_results=3
    )

    if not relevant_chunks:
        raise HTTPException(
            status_code=404,
            detail="No relevant content found in document"
        )

    try:
        answer = await generate_answer(chat_request.question, relevant_chunks)
    except Exception as e:
        print(f"LLM generation failed: {e}")
        raise HTTPException(
            status_code=503,
            detail="The AI service is temporarily unavailable (rate limited or down). Please try again shortly."
        )

    # Friendly fallback when the LLM couldn't find an answer in the
    # retrieved chunks
    if answer.strip() == "NO_INFO_FOUND":
        answer = "Sorry, no information found in the document for that question. Any other questions?"
        sources = []
    else:
        sources = [
            SourceChunk(
                text=chunk["text"],
                page_number=chunk["page_number"],
                document=chunk["filename"]
            )
            for chunk in relevant_chunks
        ]

    user_message = ChatMessage(
        document_id=chat_request.document_id,
        role="user",
        content=chat_request.question
    )
    db.add(user_message)

    assistant_message = ChatMessage(
        document_id=chat_request.document_id,
        role="assistant",
        content=answer
    )
    db.add(assistant_message)
    db.commit()

    print(f"\nQuestion from {current_user.email}: {chat_request.question}")
    print(f" Retrieved {len(relevant_chunks)} chunks")
    for chunk in relevant_chunks:
        print(f" Page {chunk['page_number']}: {chunk['text'][:100]}...")
    print(f"\n Answer: {answer[:200]}...")

    return ChatResponse(
        answer=answer,
        sources=sources
    )