import asyncio
from fastapi import HTTPException
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.chroma import delete_workspace_collection
from app.models.workspace import Workspace
from app.models.document import Document
from app.models.conversation import Conversation
from app.schemas.workspace import WorkspaceCreate, WorkspaceUpdate, WorkspaceResponse

async def create_workspace(payload: WorkspaceCreate, db: AsyncSession) -> WorkspaceResponse:
    workspace = Workspace(name=payload.name, description=payload.description)
    db.add(workspace)
    await db.flush()
    await db.refresh(workspace)
    return _to_response(workspace, 0, 0)

async def list_workspaces(db: AsyncSession) -> list[WorkspaceResponse]:
    stmt = (
        select(
            Workspace,
            func.count(func.distinct(Document.id)).label("doc_count"),
            func.count(func.distinct(Conversation.id)).label("conv_count"),
        )
        .outerjoin(Document, Workspace.id == Document.workspace_id)
        .outerjoin(Conversation, Workspace.id == Conversation.workspace_id)
        .group_by(Workspace.id)
        .order_by(Workspace.created_at.desc())
    )
    result = await db.execute(stmt)
    rows = result.all()

    responses = []
    for row in rows:
        ws = row.Workspace
        doc_count = row.doc_count
        conv_count = row.conv_count
        responses.append(_to_response(ws, doc_count, conv_count))
    return responses

async def get_workspace(workspace_id: str, db: AsyncSession) -> WorkspaceResponse:
    workspace = await get_workspace_or_404(workspace_id, db)
    doc_count = await db.scalar(
        select(func.count()).where(Document.workspace_id == workspace_id)
    )
    conv_count = await db.scalar(
        select(func.count()).where(Conversation.workspace_id == workspace_id)
    )
    return _to_response(workspace, doc_count or 0, conv_count or 0)

async def update_workspace(workspace_id: str, payload: WorkspaceUpdate, db: AsyncSession) -> WorkspaceResponse:
    workspace = await get_workspace_or_404(workspace_id, db)
    if payload.name is not None:
        workspace.name = payload.name
    if payload.description is not None:
        workspace.description = payload.description
    await db.flush()
    await db.refresh(workspace)
    return _to_response(workspace, 0, 0)

async def delete_workspace(workspace_id: str, db: AsyncSession) -> None:
    workspace = await get_workspace_or_404(workspace_id, db)
    
    await db.delete(workspace)
    # Ensure database commit is successful BEFORE deleting external resources
    await db.commit()
    
    # Clear the underlying ChromaDB vector collection
    await asyncio.to_thread(delete_workspace_collection, workspace_id)

# ── Helpers ───────────────────────────────────────────────────────────────────

async def get_workspace_or_404(workspace_id: str, db: AsyncSession) -> Workspace:
    result = await db.execute(select(Workspace).where(Workspace.id == workspace_id))
    workspace = result.scalar_one_or_none()
    if workspace is None:
        raise HTTPException(status_code=404, detail="Workspace not found")
    return workspace

def _to_response(ws: Workspace, doc_count: int, conv_count: int) -> WorkspaceResponse:
    return WorkspaceResponse(
        id=ws.id,
        name=ws.name,
        description=ws.description,
        created_at=ws.created_at,
        updated_at=ws.updated_at,
        document_count=doc_count,
        conversation_count=conv_count,
    )
