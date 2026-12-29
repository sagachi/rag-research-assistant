import re
import time

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.dependencies import get_current_user
from app.core.limiter import limiter
from app.models.database import ChatMessage, Document, User, get_db
from app.models.schemas import (
    ChatDebug,
    ChatRequest,
    ChatResponse,
    DebugChunk,
    DebugConfig,
    SourceChunk,
)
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


@router.post(
    "/",
    response_model=ChatResponse,
    response_model_exclude_unset=True,
)
@limiter.limit(settings.CHAT_RATE_LIMIT)
async def chat(
    request: Request,
    chat_request: ChatRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    debug: bool = False,
):
    """Answer a question using the user's selected document."""
    total_started = time.perf_counter()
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

    eval_debug = bool(settings.EVAL_MODE and debug)
    force_top_k = bool(settings.EVAL_MODE and chat_request.force_top_k)
    use_document_wide = is_document_wide_question(chat_request.question) and not force_top_k

    retrieval_started = time.perf_counter()
    if use_document_wide:
        relevant_chunks = get_document_chunks(chat_request.document_id)
        retrieval_mode = "document_wide"
    else:
        query_embedding = embed_query(chat_request.question)
        relevant_chunks = search_chunks(
            query_embedding=query_embedding,
            document_id=chat_request.document_id,
            n_results=settings.TOP_K,
        )
        retrieval_mode = "top_k"
    retrieval_ms = (time.perf_counter() - retrieval_started) * 1000

    if not relevant_chunks:
        raise HTTPException(
            status_code=404,
            detail="No relevant content found in document",
        )

    llm_started = time.perf_counter()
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
    llm_ms = (time.perf_counter() - llm_started) * 1000

    answer = result["answer"]
    source_passage = result["source_passage"]
    selected_chunk = None
    if answer == "NO_INFO_FOUND":
        answer = (
            "Sorry, no information found in the document for that question. "
            "Any other questions?"
        )
        sources = []
    else:
        # The model returns a 1-based passage number.
        selected_chunk = relevant_chunks[source_passage - 1]
        sources = [
            SourceChunk(
                text=selected_chunk["text"],
                page_number=selected_chunk["page_number"],
                document=selected_chunk["filename"],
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

    response_data = {"answer": answer, "sources": sources}
    if eval_debug:
        config_chunk = selected_chunk or relevant_chunks[0]
        metadata_fallback = any(
            config_chunk.get(key) is None
            for key in ("chunk_size", "chunk_overlap", "embedding_model")
        )
        debug_config = DebugConfig(
            chunk_size=config_chunk.get("chunk_size") or settings.CHUNK_SIZE,
            chunk_overlap=(
                config_chunk.get("chunk_overlap")
                if config_chunk.get("chunk_overlap") is not None
                else settings.CHUNK_OVERLAP
            ),
            embedding_model=(
                config_chunk.get("embedding_model") or settings.EMBEDDING_MODEL
            ),
            primary_model=settings.OPENROUTER_MODEL,
            temperature=settings.LLM_TEMPERATURE,
            metadata_fallback=metadata_fallback,
        )
        debug_chunks = [
            DebugChunk(
                chunk_index=chunk["chunk_index"],
                filename=chunk["filename"],
                page_number=chunk["page_number"],
                text=chunk["text"],
                distance=chunk.get("distance"),
            )
            for chunk in relevant_chunks
        ]
        response_data["debug"] = ChatDebug(
            retrieval_mode=retrieval_mode,
            k=len(relevant_chunks),
            retrieved_chunks=debug_chunks,
            selected_chunk_index=(selected_chunk["chunk_index"] if selected_chunk else None),
            model_used=result.get("model_used"),
            fallback_used=bool(result.get("fallback_used", False)),
            prompt_tokens=result.get("prompt_tokens"),
            completion_tokens=result.get("completion_tokens"),
            retrieval_ms=round(retrieval_ms, 3),
            llm_ms=round(llm_ms, 3),
            total_ms=round((time.perf_counter() - total_started) * 1000, 3),
            config=debug_config,
        )

    return ChatResponse(**response_data)
