"""
indexer.py — Stage 4 of the ingestion pipeline.

Orchestrates loading, chunking, embedding, and inserting into ChromaDB.
Updates the database status as it progresses.
"""

import asyncio
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import AsyncSessionLocal
from app.core.chroma import get_or_create_collection
from app.models.document import Document, DocumentChunk
from app.services.ingestion.loader import load_document
from app.services.ingestion.chunker import chunk_document
from app.services.ingestion.embedder import embed_chunks


async def process_document_pipeline(document_id: str, workspace_id: str, file_path: str | None, file_type: str, source_url: str | None = None) -> None:
    """
    The main ingestion background task. Runs the full pipeline for a document.
    """
    async with AsyncSessionLocal() as db:
        try:
            # 1. Get the document and mark as processing
            doc = await _get_document(db, document_id)
            if not doc:
                return
            
            doc.status = "processing"
            await db.commit()
            
            # Run the heavy CPU-bound and network-bound steps in a threadpool to not block async loop
            # 2. Load
            pages = await asyncio.to_thread(load_document, file_path, file_type, source_url)
            
            # 3. Chunk
            chunks = await asyncio.to_thread(chunk_document, pages)
            
            if not chunks:
                doc.status = "failed"
                doc.error_message = "No text extracted from document"
                await db.commit()
                return

            # 4. Embed
            embedded_payloads = await asyncio.to_thread(embed_chunks, chunks)
            
            # 5. Index into Chroma
            collection = await asyncio.to_thread(get_or_create_collection, workspace_id)
            
            ids = [p["id"] for p in embedded_payloads]
            embeddings = [p["embedding"] for p in embedded_payloads]
            documents = [p["text"] for p in embedded_payloads]
            
            # Add document_id to all metadata so we can trace back
            metadatas = []
            for p in embedded_payloads:
                meta = p["metadata"].copy()
                meta["document_id"] = document_id
                metadatas.append(meta)
            
            # Insert into ChromaDB
            await asyncio.to_thread(
                collection.add,
                ids=ids,
                embeddings=embeddings,
                documents=documents,
                metadatas=metadatas
            )
            
            # Insert into Postgres DocumentChunk table for BM25 hybrid retrieval
            db_chunks = []
            for i in range(len(ids)):
                db_chunks.append(
                    DocumentChunk(
                        id=ids[i],
                        document_id=document_id,
                        workspace_id=workspace_id,
                        content=documents[i],
                        chunk_metadata=metadatas[i]
                    )
                )
            db.add_all(db_chunks)
            
            # 6. Update database record as ready
            doc.status = "ready"
            doc.chunk_count = len(ids)
            doc.chroma_ids = ids
            await db.commit()
            
        except Exception as e:
            # Mark as failed in DB
            print(f"Error processing document {document_id}: {e}")
            try:
                await db.rollback()  # Clear any broken transaction state first
                doc = await _get_document(db, document_id)
                if doc:
                    doc.status = "failed"
                    doc.error_message = str(e)
                    await db.commit()
            except Exception as inner_e:
                print(f"Failed to update document error status: {inner_e}")


async def delete_document_from_index(document_id: str, workspace_id: str, chroma_ids: list[str] | None) -> None:
    """Removes a document's chunks from ChromaDB."""
    if not chroma_ids:
        return
        
    try:
        collection = await asyncio.to_thread(get_or_create_collection, workspace_id)
        # Chroma expects ids as a list
        await asyncio.to_thread(collection.delete, ids=chroma_ids)
    except Exception as e:
        print(f"Error removing document chunks from ChromaDB: {e}")


async def _get_document(db: AsyncSession, document_id: str) -> Document | None:
    result = await db.execute(select(Document).where(Document.id == document_id))
    return result.scalar_one_or_none()
