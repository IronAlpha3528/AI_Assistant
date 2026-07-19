"""
chunker.py — Stage 2 of the ingestion pipeline.

Splits the extracted text from pages into optimal chunks for embedding.
"""

from typing import Any
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.core.config import get_settings

settings = get_settings()

def chunk_document(pages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """
    Takes a list of page dicts [{"text": "...", "page": 1, "source": "..."}]
    and returns a list of chunk dicts. Metadata (page, source) is preserved.
    """
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.CHUNK_SIZE,
        chunk_overlap=settings.CHUNK_OVERLAP,
        separators=["\n\n", "\n", " ", ""],
    )

    chunks = []
    
    for page in pages:
        if not page["text"].strip():
            continue
            
        splits = splitter.split_text(page["text"])
        
        for i, split_text in enumerate(splits):
            chunks.append({
                "text": split_text,
                "metadata": {
                    "source": page["source"],
                    "page": page["page"],
                    "chunk_index": i
                }
            })
            
    return chunks
