from fastapi import APIRouter, Depends, status, UploadFile, File, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.document import DocumentResponse, DocumentListResponse, URLIngestRequest
from app.services import document_service

router = APIRouter(prefix="/workspaces/{workspace_id}/documents", tags=["Documents"])

@router.post("/upload", response_model=DocumentResponse, status_code=status.HTTP_202_ACCEPTED)
async def upload_document(
    workspace_id: str,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
):
    """Upload a file to a workspace and start the ingestion pipeline."""
    return await document_service.upload_document(workspace_id, background_tasks, file, db)

@router.post("/url", response_model=DocumentResponse, status_code=status.HTTP_202_ACCEPTED)
async def ingest_url(
    workspace_id: str,
    payload: URLIngestRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    """Ingest a web page URL and start the ingestion pipeline."""
    return await document_service.ingest_url(workspace_id, payload, background_tasks, db)

@router.get("/", response_model=DocumentListResponse)
async def list_documents(workspace_id: str, db: AsyncSession = Depends(get_db)):
    """List all documents in a workspace."""
    docs, total = await document_service.list_documents(workspace_id, db)
    return {"documents": docs, "total": total}

@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(workspace_id: str, document_id: str, db: AsyncSession = Depends(get_db)):
    """Delete a document from DB, ChromaDB, and disk."""
    await document_service.delete_document(workspace_id, document_id, db)
