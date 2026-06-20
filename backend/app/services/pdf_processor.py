import fitz  # PyMuPDF
from typing import List, Dict

def extract_text_by_page(pdf_bytes: bytes) -> List[Dict]:
    """
    Extracts text from a PDF file page by page.
    
    Args:
        pdf_bytes: Raw PDF file content as bytes
    
    Returns:
        A list of dicts, one per page:
        [
            { "page_number": 1, "text": "..." },
            { "page_number": 2, "text": "..." },
            ...
        ]
    """
    # Open the PDF from bytes (no need to save to disk)
    pdf_document = fitz.open(stream=pdf_bytes, filetype="pdf")
    
    pages = []
    for page_num in range(len(pdf_document)):
        page = pdf_document[page_num]
        text = page.get_text()
        
        # Skip empty pages
        if text.strip():
            pages.append({
                "page_number": page_num + 1,  # humans count from 1, not 0
                "text": text
            })
    
    pdf_document.close()
    return pages


def chunk_text(text: str, chunk_size: int = 512, overlap: int = 50) -> List[str]:
    """
    Splits a long string of text into overlapping chunks.
    
    Args:
        text: The text to split
        chunk_size: How many characters per chunk (512 default)
        overlap: How many characters to repeat between chunks
                 so context isn't lost at boundaries
    
    Returns:
        A list of text chunks
    
    Example with chunk_size=20, overlap=5:
        "Hello world this is a test of chunking"
        → ["Hello world this is a", "is a test of chunking"]
                                ^^^^^ overlapping part
    """
    chunks = []
    start = 0
    
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end]
        
        # Only add non-empty chunks
        if chunk.strip():
            chunks.append(chunk)
        
        # Move forward by chunk_size minus overlap
        # This is what creates the overlap between chunks
        start += chunk_size - overlap
    
    return chunks


def process_pdf(pdf_bytes: bytes) -> List[Dict]:
    """
    Main function — extracts text and chunks it, keeping track of 
    which page each chunk came from.
    
    Args:
        pdf_bytes: Raw PDF file content as bytes
    
    Returns:
        A list of chunk dicts with page numbers attached:
        [
            {
                "text": "The contract begins on January 1st...",
                "page_number": 1,
                "chunk_index": 0
            },
            {
                "text": "...payment terms are net 30 days...",
                "page_number": 1,
                "chunk_index": 1
            },
            ...
        ]
    """
    # Step 1: extract text page by page
    pages = extract_text_by_page(pdf_bytes)
    
    all_chunks = []
    chunk_index = 0
    
    # Step 2: chunk each page's text separately
    # Chunk per page so we always know exactly which page a chunk is from
    for page in pages:
        page_chunks = chunk_text(page["text"])
        
        for chunk_text_content in page_chunks:
            all_chunks.append({
                "text": chunk_text_content,
                "page_number": page["page_number"],
                "chunk_index": chunk_index
            })
            chunk_index += 1
    
    return all_chunks