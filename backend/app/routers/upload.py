from fastapi import APIRouter, Request, UploadFile, File, Depends, HTTPException
from sqlalchemy.orm import Session
from app.models.database import get_db, Document, User
from app.models.schemas import DocumentResponse
from app.services.s3 import upload_pdf_to_s3, delete_pdf_from_s3
from app.services.pdf_processor import process_pdf
from app.services.embedder import embed_chunks
from app.services.vector_store import store_chunks, get_collection_count
from app.core.dependencies import get_current_user
from app.core.limiter import limiter
from app.core.config import settings

router = APIRouter(prefix="/upload", tags=["upload"])

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB


@router.post("/", response_model=DocumentResponse)
@limiter.limit(settings.UPLOAD_RATE_LIMIT)
async def upload_pdf(
    request: Request,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user) 
):
    if not file.filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")

    file_bytes = await file.read()

    if len(file_bytes) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    if len(file_bytes) > MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail="File size must be under 10MB")

    s3_key = None
    document = None

    try:
        # Step 1 (Upload to S3)
        s3_key = upload_pdf_to_s3(file_bytes, file.filename)

        # Step 2 (Extract and chunk text)
        chunks = process_pdf(file_bytes)

        if len(chunks) == 0:
            raise HTTPException(
                status_code=400,
                detail="Could not extract any text from this PDF. It may be scanned or empty."
            )

        # Step 3 (Save to PostgreSQL)
        document = Document(
            filename=file.filename,
            file_path=s3_key,
            chunk_count=len(chunks),
            user_id=current_user.id  
        )
        db.add(document)
        db.commit()
        db.refresh(document)

        # Step 4 (Embed chunks)
        embedded_chunks = embed_chunks(chunks)

        # Step 5 (Store in Chroma)
        store_chunks(embedded_chunks, document.id, file.filename)

        print(f"\nProcessed {file.filename} for user {current_user.email}")
        print(f"Chunks: {len(chunks)}")
        print(f"Document ID: {document.id}")

        return document

    except HTTPException:
        raise

    except Exception as e:
        # Log the full error server-side for debugging
        print(f"Upload failed: {str(e)}")

        if s3_key:
            try:
                delete_pdf_from_s3(s3_key)
            except Exception as cleanup_error:
                print(f"Warning: failed to clean up S3 file: {cleanup_error}")

        if document:
            try:
                db.delete(document)
                db.commit()
            except Exception as cleanup_error:
                print(f"Warning: failed to clean up document record: {cleanup_error}")
                db.rollback()

        raise HTTPException(status_code=500, detail="Upload failed. Please try again.")
