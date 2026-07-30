import os
import uuid
import aiofiles
from typing import Sequence
from fastapi import HTTPException, status, UploadFile, BackgroundTasks
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.services.workspace_service import get_workspace_or_404
from app.models.document import Document
from app.schemas.document import URLIngestRequest
from app.services.ingestion.indexer import process_document_pipeline, delete_document_from_index

settings = get_settings()


async def upload_document(
    workspace_id: str,
    background_tasks: BackgroundTasks,
    file: UploadFile,
    db: AsyncSession
) -> Document:
    await get_workspace_or_404(workspace_id, db)
    
    original_filename = os.path.basename(file.filename or "unknown")
    file_type = original_filename.split(".")[-1].lower() if "." in original_filename else "txt"
    
    MAX_FILE_SIZE = 50 * 1024 * 1024
    if getattr(file, "size", 0) and getattr(file, "size", 0) > MAX_FILE_SIZE:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="File too large (max 50MB)")
    
    unique_filename = f"{uuid.uuid4()}_{original_filename}"
    file_path = os.path.join(settings.UPLOAD_DIR, unique_filename)
    
    try:
        async with aiofiles.open(file_path, "wb") as buffer:
            bytes_written = 0
            while content := await file.read(1024 * 1024):
                bytes_written += len(content)
                if bytes_written > MAX_FILE_SIZE:
                    # Clean up the partial file
                    buffer.close()
                    await asyncio.to_thread(os.remove, file_path)
                    raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="File too large (max 50MB)")
                await buffer.write(content)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save file: {e}")
        
    doc = Document(
        workspace_id=workspace_id,
        filename=unique_filename,
        original_filename=original_filename,
        file_type=file_type,
        file_path=file_path,
        status="pending"
    )
    db.add(doc)
    await db.commit()
    await db.refresh(doc)
    
    background_tasks.add_task(
        process_document_pipeline,
        document_id=doc.id,
        workspace_id=workspace_id,
        file_path=doc.file_path,
        file_type=doc.file_type
    )
    
    return doc

async def ingest_url(
    workspace_id: str,
    payload: URLIngestRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession
) -> Document:
    await get_workspace_or_404(workspace_id, db)
    
    original_filename = payload.title or payload.url
    
    doc = Document(
        workspace_id=workspace_id,
        filename=original_filename,
        original_filename=original_filename,
        file_type="url",
        source_url=payload.url,
        status="pending"
    )
    db.add(doc)
    await db.commit()
    await db.refresh(doc)
    
    background_tasks.add_task(
        process_document_pipeline,
        document_id=doc.id,
        workspace_id=workspace_id,
        file_path=None,
        file_type="url",
        source_url=payload.url
    )
    
    return doc

async def list_documents(workspace_id: str, db: AsyncSession) -> tuple[Sequence[Document], int]:
    await get_workspace_or_404(workspace_id, db)
    
    result = await db.execute(
        select(Document)
        .where(Document.workspace_id == workspace_id)
        .order_by(Document.created_at.desc())
    )
    docs = result.scalars().all()
    
    return docs, len(docs)

async def delete_document(workspace_id: str, document_id: str, db: AsyncSession) -> None:
    result = await db.execute(
        select(Document).where(Document.id == document_id, Document.workspace_id == workspace_id)
    )
    doc = result.scalar_one_or_none()
    
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
        
    # Delete DB record and commit BEFORE irreversible external actions
    await db.delete(doc)
    await db.commit()
    
    # Remove from ChromaDB (blocking, but fast)
    await delete_document_from_index(doc.id, workspace_id, doc.chroma_ids)
    
    # Remove file from disk
    if doc.file_path and await asyncio.to_thread(os.path.exists, doc.file_path):
        try:
            await asyncio.to_thread(os.remove, doc.file_path)
        except OSError:
            pass # Ignore if already deleted
