import asyncio
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.search import SearchRequest, SearchResponse
from app.services.search_service import search_documents as search_documents_service

router = APIRouter(prefix="/search", tags=["Search"])

@router.post("/", response_model=SearchResponse)
async def search_documents(
    req: SearchRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Perform standalone hybrid semantic + keyword search over a workspace's documents.
    Uses query rewriting, BM25, ChromaDB vector retrieval, and cross-encoder re-ranking.
    """
    return await search_documents_service(req, db)
