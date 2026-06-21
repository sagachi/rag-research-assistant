from fastapi import APIRouter, UploadFile, File, Depends, HTTPException
from sqlalchemy.orm import Session
from app.models.database import get_db, Document
from app.models.schemas import DocumentResponse
from app.services.s3 import upload_pdf_to_s3
from app.services.pdf_processor import process_pdf
from app.services.embedder import embed_chunks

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

    # Upload to S3
    s3_key = upload_pdf_to_s3(file_bytes, file.filename)

    # Process PDF into chunks
    chunks = process_pdf(file_bytes)

    # Embed the chunks
    embedded_chunks = embed_chunks(chunks)

    # Save document metadata to PostgreSQL
    document = Document(
        filename=file.filename,
        file_path=s3_key,
        chunk_count=len(chunks)  # Now we store the real chunk count!
    )
    db.add(document)
    db.commit()
    db.refresh(document)

    # Print chunks to terminal
    print(f"\n Processed {file.filename}")
    print(f"Total chunks: {len(chunks)}")
    print(f"Embedding size: {len(embedded_chunks[0]['embedding'])} dimensions")
    print(f"First chunk page: {embedded_chunks[0]['page_number']}")
    print(f"First embedding preview: {embedded_chunks[0]['embedding'][:5]}")

    return document