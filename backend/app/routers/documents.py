from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.models.database import get_db, Document, ChatMessage, User
from app.models.schemas import DocumentResponse, ChatMessageResponse
from app.services.s3 import delete_pdf_from_s3
from app.services.vector_store import delete_document_chunks
from app.core.dependencies import get_current_user

router = APIRouter(prefix="/documents", tags=["documents"])


@router.get("/", response_model=List[DocumentResponse])
def list_documents(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)  
):
    """
    Returns only the current user's documents
    """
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
    current_user: User = Depends(get_current_user)  
):
    """
    Returns a single document + its chat history
    """
    document = (
        db.query(Document)
        .filter(Document.id == document_id, Document.user_id == current_user.id)   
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
        "messages": [ChatMessageResponse.model_validate(m) for m in messages]
    }


@router.delete("/{document_id}")
def delete_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)   
):
    """
    Deletes a document completely
    """
    document = (
        db.query(Document)
        .filter(Document.id == document_id, Document.user_id == current_user.id)  
        .first()
    )
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    try:
        delete_pdf_from_s3(document.file_path)
    except Exception as e:
        print(f"Warning: failed to delete from S3: {e}")

    try:
        delete_document_chunks(document_id)
    except Exception as e:
        print(f"Warning: failed to delete from Chroma: {e}")

    db.query(ChatMessage).filter(ChatMessage.document_id == document_id).delete()

    db.delete(document)
    db.commit()

    return {"message": f"Document {document_id} deleted successfully"}