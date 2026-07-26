import asyncio
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.workspace import Workspace
from app.schemas.search import SearchRequest, SearchResponse, SearchHit
from app.services.retrieval.query_rewriter import rewrite_query
from app.services.retrieval.hybrid_retriever import HybridRetriever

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
    # 1. Verify workspace exists
    ws_result = await db.execute(select(Workspace).where(Workspace.id == req.workspace_id))
    if not ws_result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Workspace not found")

    # 2. Rewrite query into variants
    query_variants = await rewrite_query(req.query)

    # 3. Retrieve using HybridRetriever in a thread pool to avoid blocking the event loop
    retriever = HybridRetriever(req.workspace_id)
    raw_hits = await asyncio.to_thread(retriever.retrieve, query_variants, req.top_k)

    # 4. Format into response schema
    results = [
        SearchHit(
            content=hit.get("content", ""),
            metadata=hit.get("metadata", {}),
        )
        for hit in raw_hits
    ]

    return SearchResponse(
        query_variants=query_variants,
        results=results,
        total=len(results),
    )
