from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, BackgroundTasks
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
import os
import shutil
import uuid
import aiofiles
from pathlib import Path

from app.core.database import get_db
from app.core.config import get_settings
from app.models.workspace import Workspace
from app.models.document import Document
from app.schemas.document import DocumentResponse, DocumentListResponse, URLIngestRequest
from app.services.ingestion.indexer import process_document_pipeline, delete_document_from_index

settings = get_settings()

router = APIRouter(prefix="/workspaces/{workspace_id}/documents", tags=["Documents"])


@router.post("/upload", response_model=DocumentResponse, status_code=status.HTTP_202_ACCEPTED)
async def upload_document(
    workspace_id: str,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
):
    """Upload a file to a workspace and start the ingestion pipeline."""
    # Verify workspace exists
    await _verify_workspace(workspace_id, db)
    
    # Save file to disk
    # Sanitize filename to prevent path traversal
    original_filename = os.path.basename(file.filename or "unknown")
    file_type = original_filename.split(".")[-1].lower() if "." in original_filename else "txt"
    
    # Enforce maximum file size (50MB)
    MAX_FILE_SIZE = 50 * 1024 * 1024
    if getattr(file, "size", 0) > MAX_FILE_SIZE:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="File too large (max 50MB)")
    
    # Generate unique filename to prevent collisions
    unique_filename = f"{uuid.uuid4()}_{original_filename}"
    file_path = os.path.join(settings.UPLOAD_DIR, unique_filename)
    
    try:
        # Use aiofiles for asynchronous file writing to avoid blocking the event loop
        async with aiofiles.open(file_path, "wb") as buffer:
            while content := await file.read(1024 * 1024):  # 1MB chunks
                await buffer.write(content)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save file: {e}")
        
    # Create database record
    doc = Document(
        workspace_id=workspace_id,
        filename=unique_filename,
        original_filename=original_filename,
        file_type=file_type,
        file_path=file_path,
        status="pending"
    )
    db.add(doc)
    # Commit transaction explicitly before starting the background task to avoid race conditions
    await db.commit()
    await db.refresh(doc)
    
    # Trigger background ingestion task
    background_tasks.add_task(
        process_document_pipeline,
        document_id=doc.id,
        workspace_id=workspace_id,
        file_path=doc.file_path,
        file_type=doc.file_type
    )
    
    return doc


@router.post("/url", response_model=DocumentResponse, status_code=status.HTTP_202_ACCEPTED)
async def ingest_url(
    workspace_id: str,
    payload: URLIngestRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    """Ingest a web page URL and start the ingestion pipeline."""
    await _verify_workspace(workspace_id, db)
    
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
    await db.flush()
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


@router.get("/", response_model=DocumentListResponse)
async def list_documents(workspace_id: str, db: AsyncSession = Depends(get_db)):
    """List all documents in a workspace."""
    await _verify_workspace(workspace_id, db)
    
    result = await db.execute(
        select(Document)
        .where(Document.workspace_id == workspace_id)
        .order_by(Document.created_at.desc())
    )
    docs = result.scalars().all()
    
    return {"documents": docs, "total": len(docs)}


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(workspace_id: str, document_id: str, db: AsyncSession = Depends(get_db)):
    """Delete a document from DB, ChromaDB, and disk."""
    result = await db.execute(
        select(Document).where(Document.id == document_id, Document.workspace_id == workspace_id)
    )
    doc = result.scalar_one_or_none()
    
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
        
    # Remove from ChromaDB (blocking, but fast)
    await delete_document_from_index(doc.id, workspace_id, doc.chroma_ids)
    
    # Remove file from disk
    if doc.file_path and os.path.exists(doc.file_path):
        try:
            os.remove(doc.file_path)
        except OSError:
            pass # Ignore if already deleted
            
    # Delete DB record
    await db.delete(doc)
    await db.commit()


# ── Helpers ───────────────────────────────────────────────────────────────────

async def _verify_workspace(workspace_id: str, db: AsyncSession) -> None:
    result = await db.execute(select(Workspace).where(Workspace.id == workspace_id))
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Workspace not found")
