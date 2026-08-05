import chromadb
from pathlib import Path
from typing import List, Dict
from app.core.config import settings

persist_path = Path(settings.CHROMA_PERSIST_DIR).resolve()
persist_path.mkdir(parents=True, exist_ok=True)

# Initialize Chroma client
# This runs Chroma locally (embedded) and persists data to CHROMA_PERSIST_DIR
client = chromadb.PersistentClient(path=str(persist_path))

# Get or create our collection
collection = client.get_or_create_collection(
    name="pdf_chunks",
    metadata={"hnsw:space": "cosine"}  # Use cosine similarity for searching
)


def store_chunks(embedded_chunks: List[Dict], document_id: int, filename: str) -> int:
    """
    Stores embedded chunks in Chroma with metadata for source transparency.

    Args:
        embedded_chunks: List of chunk dicts with embeddings attached
                        (output from embedder.py)
        document_id: The PostgreSQL document ID
        filename: The original PDF filename

    Returns:
        Number of chunks stored
    """
    # Prepare data in the format Chroma expects
    ids = []          # Unique ID for each chunk
    embeddings = []   # The vectors
    documents = []    # The actual chunk text
    metadatas = []    # Page numbers, doc info etc.

    for chunk in embedded_chunks:
        # Create a unique ID combining document_id and chunk_index
        chunk_id = f"doc{document_id}_chunk{chunk['chunk_index']}"

        ids.append(chunk_id)
        embeddings.append(chunk["embedding"])
        documents.append(chunk["text"])
        metadatas.append({
            "document_id": document_id,
            "filename": filename,
            "page_number": chunk["page_number"],
            "chunk_index": chunk["chunk_index"]
        })

    # Store everything in Chroma in one batch operation
    collection.add(
        ids=ids,
        embeddings=embeddings,
        documents=documents,
        metadatas=metadatas
    )

    return len(ids)


def search_chunks(query_embedding: List[float], document_id: int, n_results: int = 3) -> List[Dict]:
    """
    Searches Chroma for the most similar chunks to a query.
    This is the retrieval step in RAG.

    Args:
        query_embedding: The embedded user question (from embedder.py)
        document_id: Only search chunks from this specific document
        n_results: How many chunks to return (default 3)

    Returns:
        List of the most relevant chunks with source metadata:
        [
            {
                "text": "Payment terms are net 30 days...",
                "page_number": 1,
                "filename": "contract.pdf",
                "distance": 0.21  # lower = more similar
            },
            ...
        ]
    """
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=n_results,
        where={"document_id": document_id},  # Only search this document's chunks
        include=["documents", "metadatas", "distances"]
    )

    # Reformat results into a clean list of dicts
    chunks = []
    for i in range(len(results["ids"][0])):
        chunks.append({
            "text": results["documents"][0][i],
            "page_number": results["metadatas"][0][i]["page_number"],
            "filename": results["metadatas"][0][i]["filename"],
            "chunk_index": results["metadatas"][0][i]["chunk_index"],
            "distance": results["distances"][0][i]
        })

    return chunks


def delete_document_chunks(document_id: int) -> bool:
    """
    Deletes all chunks belonging to a specific document.
    Called when a user deletes a PDF.

    Args:
        document_id: The PostgreSQL document ID

    Returns:
        True if deleted successfully
    """
    collection.delete(
        where={"document_id": document_id}
    )
    return True


def get_collection_count() -> int:
    """
    Returns the total number of chunks stored in Chroma.
    """
    return collection.count()