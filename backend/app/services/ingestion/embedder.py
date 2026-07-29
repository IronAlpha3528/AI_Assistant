"""
embedder.py — Stage 3 of the ingestion pipeline.

Generates embeddings for chunks using Google Gemini models.
"""

from langchain_google_genai import GoogleGenerativeAIEmbeddings
from typing import Any
import uuid

from app.core.config import get_settings

settings = get_settings()

def get_embeddings_model() -> GoogleGenerativeAIEmbeddings:
    """Returns the configured embedding model."""
    return GoogleGenerativeAIEmbeddings(
        model=settings.EMBEDDING_MODEL,
        google_api_key=settings.GOOGLE_API_KEY # type: ignore
    )

def embed_chunks(chunks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """
    Takes a list of chunk dicts (with 'text' and 'metadata') and generates
    embeddings. Returns a format ready for ChromaDB.
    """
    if not chunks:
        return []

    model = get_embeddings_model()
    
    # We only want to embed the text
    texts = [chunk["text"] for chunk in chunks]
    
    # Generate embeddings in batch
    embeddings = model.embed_documents(texts)
    
    # Assemble the final structure for Chroma
    chroma_payloads = []
    for i, chunk in enumerate(chunks):
        chroma_payloads.append({
            "id": str(uuid.uuid4()),
            "text": chunk["text"],
            "embedding": embeddings[i],
            "metadata": chunk["metadata"]
        })
        
    return chroma_payloads
