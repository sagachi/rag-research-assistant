import chromadb
from pathlib import Path
from typing import Dict, List

from app.core.config import settings


persist_path = Path(settings.CHROMA_PERSIST_DIR).resolve()
persist_path.mkdir(parents=True, exist_ok=True)

# Initialize Chroma client.
# This runs Chroma locally and persists data to CHROMA_PERSIST_DIR.
client = chromadb.PersistentClient(path=str(persist_path))

# Get or create our collection.
collection = client.get_or_create_collection(
    name="pdf_chunks",
    metadata={"hnsw:space": "cosine"},
)


def store_chunks(embedded_chunks: List[Dict], document_id: int, filename: str) -> int:
    """Store embedded chunks in Chroma with their source metadata."""
    ids = []
    embeddings = []
    documents = []
    metadatas = []

    for chunk in embedded_chunks:
        chunk_id = f"doc{document_id}_chunk{chunk['chunk_index']}"

        ids.append(chunk_id)
        embeddings.append(chunk["embedding"])
        documents.append(chunk["text"])
        metadatas.append(
            {
                "document_id": document_id,
                "filename": filename,
                "page_number": chunk["page_number"],
                "chunk_index": chunk["chunk_index"],
                "chunk_size": settings.CHUNK_SIZE,
                "chunk_overlap": settings.CHUNK_OVERLAP,
                "embedding_model": settings.EMBEDDING_MODEL,
            }
        )

    collection.add(
        ids=ids,
        embeddings=embeddings,
        documents=documents,
        metadatas=metadatas,
    )

    return len(ids)


def search_chunks(
    query_embedding: List[float],
    document_id: int,
    n_results: int = 3,
) -> List[Dict]:
    """Return the most similar chunks from one document."""
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=n_results,
        where={"document_id": document_id},
        include=["documents", "metadatas", "distances"],
    )

    chunks = []

    for i in range(len(results["ids"][0])):
        metadata = results["metadatas"][0][i]
        chunks.append(
            {
                "text": results["documents"][0][i],
                "page_number": metadata["page_number"],
                "filename": metadata["filename"],
                "chunk_index": metadata["chunk_index"],
                "distance": results["distances"][0][i],
                "chunk_size": metadata.get("chunk_size"),
                "chunk_overlap": metadata.get("chunk_overlap"),
                "embedding_model": metadata.get("embedding_model"),
            }
        )

    return chunks


def get_document_chunks(document_id: int) -> List[Dict]:
    """Return every stored chunk from one document in its original order."""
    results = collection.get(
        where={"document_id": document_id},
        include=["documents", "metadatas"],
    )

    chunks = []

    for i, text in enumerate(results["documents"] or []):
        metadata = results["metadatas"][i]

        chunks.append(
            {
                "text": text,
                "page_number": metadata["page_number"],
                "filename": metadata["filename"],
                "chunk_index": metadata["chunk_index"],
                "distance": None,
                "chunk_size": metadata.get("chunk_size"),
                "chunk_overlap": metadata.get("chunk_overlap"),
                "embedding_model": metadata.get("embedding_model"),
            }
        )

    chunks.sort(key=lambda chunk: chunk["chunk_index"])
    return chunks


def delete_document_chunks(document_id: int) -> bool:
    """Delete all chunks belonging to one document."""
    collection.delete(where={"document_id": document_id})
    return True


def get_collection_count() -> int:
    """Return the total number of chunks stored in Chroma."""
    return collection.count()
