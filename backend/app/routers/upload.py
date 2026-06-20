from fastapi import APIRouter, UploadFile, File, Depends, HTTPException
from sqlalchemy.orm import Session
from app.models.database import get_db, Document
from app.models.schemas import DocumentResponse
from app.services.s3 import upload_pdf_to_s3

router = APIRouter(prefix="/upload", tags=["upload"])

@router.post("/", response_model=DocumentResponse)
async def upload_pdf(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """
    Accepts a PDF file upload, stores it in S3,
    and saves the document metadata in PostgreSQL.
    """
    # Validate file is a PDF
    if not file.filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")

    # Read the file bytes
    file_bytes = await file.read()

    # Upload to S3 and get back the path
    s3_key = upload_pdf_to_s3(file_bytes, file.filename)

    # Save document metadata to PostgreSQL
    document = Document(
        filename=file.filename,
        file_path=s3_key,
        chunk_count=0  # Will update this after chunking in Day 4
    )
    db.add(document)
    db.commit()
    db.refresh(document)

    return document