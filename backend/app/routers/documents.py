from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from app.core.dependencies import get_current_user
from app.models.database import ChatMessage, Document, User, get_db
from app.models.schemas import ChatMessageResponse, DocumentResponse
from app.services.s3 import delete_pdf_from_s3
from app.services.vector_store import delete_document_chunks


router = APIRouter(prefix="/documents", tags=["documents"])


@router.get("/", response_model=List[DocumentResponse])
def list_documents(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return only the current user's documents."""
    documents = (
        db.query(Document)
        .filter(Document.user_id == current_user.id)
        .order_by(Document.upload_date.desc())
        .all()
    )
    return documents


@router.get("/{document_id}")
def get_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return one document and its chat history."""
    document = (
        db.query(Document)
        .filter(
            Document.id == document_id,
            Document.user_id == current_user.id,
        )
        .first()
    )

    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    messages = (
        db.query(ChatMessage)
        .filter(ChatMessage.document_id == document_id)
        .order_by(ChatMessage.created_at.asc())
        .all()
    )

    return {
        "document": DocumentResponse.model_validate(document),
        "messages": [ChatMessageResponse.model_validate(message) for message in messages],
    }


@router.delete("/{document_id}")
def delete_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Delete a document after its S3 file and Chroma chunks are removed."""
    document = (
        db.query(Document)
        .filter(
            Document.id == document_id,
            Document.user_id == current_user.id,
        )
        .first()
    )

    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    cleanup_errors = []

    # Try both external cleanups. Keep the database rows if either one fails,
    # so the caller can retry the deletion.
    try:
        chunks_deleted = delete_document_chunks(document_id)
        if chunks_deleted is False:
            raise RuntimeError("Chroma reported that the chunks were not deleted")
    except Exception as exc:
        cleanup_errors.append(f"Chroma cleanup failed: {exc}")

    try:
        pdf_deleted = delete_pdf_from_s3(document.file_path)
        if pdf_deleted is False:
            raise RuntimeError("S3 reported that the PDF was not deleted")
    except Exception as exc:
        cleanup_errors.append(f"S3 cleanup failed: {exc}")

    if cleanup_errors:
        print(
            f"Document {document_id} cleanup failed: "
            + "; ".join(cleanup_errors)
        )
        raise HTTPException(
            status_code=503,
            detail=(
                "Document storage cleanup failed. The document and chat records "
                "were kept so deletion can be retried."
            ),
        )

    try:
        db.query(ChatMessage).filter(
            ChatMessage.document_id == document_id
        ).delete()
        db.delete(document)
        db.commit()
    except Exception as exc:
        db.rollback()
        print(f"Database deletion failed for document {document_id}: {exc}")
        raise HTTPException(
            status_code=500,
            detail=(
                "Document storage was cleaned up, but the database deletion "
                "failed. The document record was kept so deletion can be retried."
            ),
        )

    return {"message": f"Document {document_id} deleted successfully"}