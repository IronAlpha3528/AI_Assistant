"""
chunker.py — Stage 2 of the ingestion pipeline.

Splits the extracted text from pages into optimal chunks for embedding.
"""

from typing import Any
from langchain_text_splitters import RecursiveCharacterTextSplitter, MarkdownTextSplitter

from app.core.config import get_settings

settings = get_settings()

def chunk_document(pages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """
    Takes a list of page dicts [{"text": "...", "page": 1, "source": "..."}]
    and returns a list of chunk dicts. Metadata (page, source) is preserved.
    """
    chunks = []
    
    for page in pages:
        if not page["text"].strip():
            continue
            
        source = page.get("source", "").lower()
        
        if source.endswith(".md") or source.endswith(".markdown"):
            splitter = MarkdownTextSplitter(
                chunk_size=settings.CHUNK_SIZE,
                chunk_overlap=settings.CHUNK_OVERLAP,
            )
        elif source.endswith(".csv") or source.endswith(".xlsx"):
            # Use larger chunks and avoid overlapping rows for tabular data
            splitter = RecursiveCharacterTextSplitter(
                chunk_size=settings.CHUNK_SIZE * 4,
                chunk_overlap=0,
                separators=["\n\n", "\n"]
            )
        else:
            splitter = RecursiveCharacterTextSplitter(
                chunk_size=settings.CHUNK_SIZE,
                chunk_overlap=settings.CHUNK_OVERLAP,
                separators=["\n\n", "\n", " ", ""],
            )
            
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
