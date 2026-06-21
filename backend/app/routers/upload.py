from fastapi import APIRouter, UploadFile, File, Depends, HTTPException
from sqlalchemy.orm import Session
from app.models.database import get_db, Document
from app.models.schemas import DocumentResponse
from app.services.s3 import upload_pdf_to_s3
from app.services.pdf_processor import process_pdf
from app.services.embedder import embed_chunks
from app.services.vector_store import store_chunks, get_collection_count

router = APIRouter(prefix="/upload", tags=["upload"])

@router.post("/", response_model=DocumentResponse)
async def upload_pdf(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    # Validate file is a PDF
    if not file.filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")

    # Read the file bytes
    file_bytes = await file.read()

    # Step 1 (Upload raw PDF to S3)
    s3_key = upload_pdf_to_s3(file_bytes, file.filename)

    # Step 2 (Extract text and chunk it)
    chunks = process_pdf(file_bytes)

    # Step 3 (Save document metadata to PostgreSQL first)
    # We need the document ID before storing in Chroma
    document = Document(
        filename=file.filename,
        file_path=s3_key,
        chunk_count=len(chunks)
    )
    db.add(document)
    db.commit()
    db.refresh(document)

    # Step 4 (Embed the chunks)
    embedded_chunks = embed_chunks(chunks)

    # Step 5 (Store vectors + metadata in Chroma)
    stored_count = store_chunks(embedded_chunks, document.id, file.filename)

    # Print summary to terminal
    print(f"\nProcessed {file.filename}")
    print(f"Chunks: {stored_count}")
    print(f"Total chunks in Chroma: {get_collection_count()}")
    print(f"Document ID: {document.id}")

    return document