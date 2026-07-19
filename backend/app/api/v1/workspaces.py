from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

import asyncio
from app.core.database import get_db
from app.core.chroma import delete_workspace_collection
from app.models.workspace import Workspace
from app.models.document import Document
from app.models.conversation import Conversation
from app.schemas.workspace import WorkspaceCreate, WorkspaceUpdate, WorkspaceResponse

router = APIRouter(prefix="/workspaces", tags=["Workspaces"])


@router.post("/", response_model=WorkspaceResponse, status_code=status.HTTP_201_CREATED)
async def create_workspace(
    payload: WorkspaceCreate,
    db: AsyncSession = Depends(get_db),
):
    workspace = Workspace(name=payload.name, description=payload.description)
    db.add(workspace)
    await db.flush()
    await db.refresh(workspace)
    return _to_response(workspace, 0, 0)


@router.get("/", response_model=list[WorkspaceResponse])
async def list_workspaces(db: AsyncSession = Depends(get_db)):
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


@router.get("/{workspace_id}", response_model=WorkspaceResponse)
async def get_workspace(workspace_id: str, db: AsyncSession = Depends(get_db)):
    workspace = await _get_or_404(workspace_id, db)
    doc_count = await db.scalar(
        select(func.count()).where(Document.workspace_id == workspace_id)
    )
    conv_count = await db.scalar(
        select(func.count()).where(Conversation.workspace_id == workspace_id)
    )
    return _to_response(workspace, doc_count or 0, conv_count or 0)


@router.patch("/{workspace_id}", response_model=WorkspaceResponse)
async def update_workspace(
    workspace_id: str,
    payload: WorkspaceUpdate,
    db: AsyncSession = Depends(get_db),
):
    workspace = await _get_or_404(workspace_id, db)
    if payload.name is not None:
        workspace.name = payload.name
    if payload.description is not None:
        workspace.description = payload.description
    await db.flush()
    await db.refresh(workspace)
    return _to_response(workspace, 0, 0)


@router.delete("/{workspace_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_workspace(workspace_id: str, db: AsyncSession = Depends(get_db)):
    workspace = await _get_or_404(workspace_id, db)
    # Clear the underlying ChromaDB vector collection first
    await asyncio.to_thread(delete_workspace_collection, workspace_id)
    await db.delete(workspace)


# ── Helpers ───────────────────────────────────────────────────────────────────

async def _get_or_404(workspace_id: str, db: AsyncSession) -> Workspace:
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
