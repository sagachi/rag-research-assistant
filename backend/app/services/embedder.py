from sentence_transformers import SentenceTransformer
from typing import List, Dict
import numpy as np
from app.core.config import settings

EMBEDDING_MODEL_NAME = settings.EMBEDDING_MODEL

# Load the model once when the module is imported
# This downloads ~90MB on first run, then caches it locally
print("Loading embedding model...")
model = SentenceTransformer(EMBEDDING_MODEL_NAME)
print("Embedding model loaded!")


def embed_chunks(chunks: List[Dict]) -> List[Dict]:
    """
    Takes a list of chunk dicts (from pdf_processor.py) and adds
    an embedding vector to each one.

    Args:
        chunks: List of dicts with keys: text, page_number, chunk_index
                [
                    {
                        "text": "The contract begins...",
                        "page_number": 1,
                        "chunk_index": 0
                    },
                    ...
                ]

    Returns:
        Same list but with "embedding" added to each dict:
                [
                    {
                        "text": "The contract begins...",
                        "page_number": 1,
                        "chunk_index": 0,
                        "embedding": [0.21, -0.54, 0.87, ...]
                    },
                    ...
                ]
    """
    # Extract just the text from each chunk for batch embedding
    texts = [chunk["text"] for chunk in chunks]

    # Embed all chunks at once — much faster than one at a time
    # show_progress_bar=True prints a progress bar in the terminal
    embeddings = model.encode(texts, show_progress_bar=True)

    # Add the embedding back to each chunk dict
    for i, chunk in enumerate(chunks):
        # Convert numpy array to regular Python list for JSON serialization
        chunk["embedding"] = embeddings[i].tolist()

    return chunks


def embed_query(query: str) -> List[float]:
    """
    Embeds a user's question into a vector so we can search
    Chroma for similar chunks.

    Args:
        query: The user's question as a string

    Returns:
        A vector (list of floats) representing the question
    """
    embedding = model.encode(query)
    return embedding.tolist()
