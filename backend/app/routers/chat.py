from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.models.database import get_db, Document, ChatMessage
from app.models.schemas import ChatRequest, ChatResponse, SourceChunk
from app.services.embedder import embed_query
from app.services.vector_store import search_chunks
from app.services.llm import generate_answer

router = APIRouter(prefix="/chat", tags=["chat"])

@router.post("/", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    db: Session = Depends(get_db)
):
    """
    Main chat endpoint (full RAG pipeline in one place):
    1. Embed the question
    2. Search Chroma for relevant chunks
    3. Send chunks to LLM
    4. Return answer + sources
    """
    # Verify the document exists in PostgreSQL
    document = db.query(Document).filter(Document.id == request.document_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    # Step 1 — Embed the user's question
    query_embedding = embed_query(request.question)

    # Step 2 — Search Chroma for the most relevant chunks
    relevant_chunks = search_chunks(
        query_embedding=query_embedding,
        document_id=request.document_id,
        n_results=3  # Get top 3 most relevant chunks
    )

    if not relevant_chunks:
        raise HTTPException(
            status_code=404,
            detail="No relevant content found in document"
        )

    # Step 3 — Generate answer using OpenRouter LLM
    answer = await generate_answer(request.question, relevant_chunks)

    # Step 4 — Save the conversation to PostgreSQL
    # Save user message
    user_message = ChatMessage(
        document_id=request.document_id,
        role="user",
        content=request.question
    )
    db.add(user_message)

    # Save assistant response
    assistant_message = ChatMessage(
        document_id=request.document_id,
        role="assistant",
        content=answer
    )
    db.add(assistant_message)
    db.commit()

    # Step 5 — Build source chunks for transparency
    sources = [
        SourceChunk(
            text=chunk["text"],
            page_number=chunk["page_number"],
            document=chunk["filename"]
        )
        for chunk in relevant_chunks
    ]

    # Print to terminal for debugging
    print(f"\n Question: {request.question}")
    print(f" Retrieved {len(relevant_chunks)} chunks")
    for chunk in relevant_chunks:
        print(f" Page {chunk['page_number']}: {chunk['text'][:100]}...")
    print(f"\n Answer: {answer[:200]}...")

    return ChatResponse(
        answer=answer,
        sources=sources
    )