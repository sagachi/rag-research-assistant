from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.models.database import get_db, Document, ChatMessage
from app.models.schemas import DocumentResponse, ChatMessageResponse
from app.services.s3 import delete_pdf_from_s3
from app.services.vector_store import delete_document_chunks

router = APIRouter(prefix="/documents", tags=["documents"])


@router.get("/", response_model=List[DocumentResponse])
def list_documents(db: Session = Depends(get_db)):
    """
    Returns all uploaded documents.
    The frontend uses this to show the user's document library.
    """
    documents = db.query(Document).order_by(Document.upload_date.desc()).all()
    return documents


@router.get("/{document_id}")
def get_document(document_id: int, db: Session = Depends(get_db)):
    """
    Returns a single document along with its full chat history.
    Used when a user clicks into a specific document to continue chatting.
    """
    document = db.query(Document).filter(Document.id == document_id).first()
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
        "messages": [ChatMessageResponse.model_validate(m) for m in messages]
    }


@router.delete("/{document_id}")
def delete_document(document_id: int, db: Session = Depends(get_db)):
    """
    Deletes a document completely (from S3, PostgreSQL, and Chroma.)
    This keeps all three systems in sync.
    """
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    # Step 1 (delete the file from S3)
    try:
        delete_pdf_from_s3(document.file_path)
    except Exception as e:
        print(f"Warning: failed to delete from S3: {e}")

    # Step 2 (delete the vectors from Chroma)
    try:
        delete_document_chunks(document_id)
    except Exception as e:
        print(f"Warning: failed to delete from Chroma: {e}")

    # Step 3 (delete chat messages (must happen before deleting the document
    # because of the foreign key constraint)
    db.query(ChatMessage).filter(ChatMessage.document_id == document_id).delete()

    # Step 4 (delete the document record itself)
    db.delete(document)
    db.commit()

    return {"message": f"Document {document_id} deleted successfully"}