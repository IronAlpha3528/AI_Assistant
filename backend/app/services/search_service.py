from sqlalchemy.ext.asyncio import AsyncSession
from app.schemas.search import SearchRequest, SearchResponse, SearchHit
from app.services.retrieval.query_rewriter import rewrite_query
from app.services.retrieval.hybrid_retriever import HybridRetriever
from app.services.workspace_service import get_workspace_or_404

async def search_documents(req: SearchRequest, db: AsyncSession) -> SearchResponse:
    # 1. Verify workspace exists
    await get_workspace_or_404(req.workspace_id, db)

    # 2. Rewrite query into variants
    query_variants = await rewrite_query(req.query)

    # 3. Retrieve using HybridRetriever
    retriever = HybridRetriever(req.workspace_id)
    raw_hits = await retriever.retrieve(query_variants, req.top_k)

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
