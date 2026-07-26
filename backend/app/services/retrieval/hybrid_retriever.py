"""
hybrid_retriever.py

Combines ChromaDB vector search and BM25 keyword search, merges and
deduplicates results, then passes them through a cross-encoder re-ranker.

Pipeline:
  1. query_rewriter  → 2-3 search variants
  2. ChromaDB        → top-20 semantic hits (per variant, deduplicated)
  3. BM25            → top-20 keyword hits  (over the same corpus)
  4. Merge + dedup
  5. cross-encoder   → top-5 re-ranked results returned to agent
"""
import logging
from sqlalchemy import select, func
from app.core.database import AsyncSessionLocal
from app.models.document import DocumentChunk
from app.core.chroma import get_or_create_collection
from app.services.retrieval.reranker import rerank

logger = logging.getLogger(__name__)

# Vector retrieval: how many candidates per query variant
_VECTOR_K = 20
# BM25 retrieval: top-K from keyword pass
_BM25_K = 20
# Final top-k after re-ranking
_FINAL_K = 5


class HybridRetriever:
    """
    Hybrid semantic + keyword retriever for a single workspace collection.
    """

    def __init__(self, workspace_id: str):
        self.workspace_id = workspace_id
        self._collection = get_or_create_collection(workspace_id)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def retrieve(self, queries: list[str], final_k: int = _FINAL_K) -> list[dict]:
        """
        Run hybrid retrieval over a list of query variants and return
        final_k re-ranked documents.
        """
        candidates: list[dict] = []

        # ── 1. Vector search over all query variants ──────────────────
        seen_ids: set[str] = set()
        for q in queries:
            vector_hits = self._vector_search(q, k=_VECTOR_K)
            for doc in vector_hits:
                doc_id = doc.get("metadata", {}).get("chunk_id") or doc.get("content", "")[:64]
                if doc_id not in seen_ids:
                    seen_ids.add(doc_id)
                    candidates.append(doc)

        # ── 2. BM25 pass using PostgreSQL full-text search ────────────
        if queries:
            primary_query = queries[0]
            bm25_hits = await self._bm25_search(primary_query, k=_BM25_K)
            for doc in bm25_hits:
                doc_id = doc.get("metadata", {}).get("chunk_id") or doc.get("content", "")[:64]
                if doc_id not in seen_ids:
                    seen_ids.add(doc_id)
                    candidates.append(doc)

        if not candidates:
            return []

        # ── 3. Cross-encoder re-ranking ───────────────────────────────
        primary_query = queries[0]
        return rerank(primary_query, candidates, top_k=final_k)

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _vector_search(self, query: str, k: int) -> list[dict]:
        try:
            results = self._collection.query(query_texts=[query], n_results=k)
            docs = results.get("documents", [[]])[0] if results.get("documents") else []
            mds = results.get("metadatas", [[]])[0] if results.get("metadatas") else []
            return [{"content": d, "metadata": m} for d, m in zip(docs, mds)]
        except Exception as e:
            logger.error(f"Vector search failed: {e}")
            return []

    async def _bm25_search(self, query: str, k: int) -> list[dict]:
        try:
            async with AsyncSessionLocal() as db:
                ts_query = func.websearch_to_tsquery("english", query)
                ts_vector = func.to_tsvector("english", DocumentChunk.content)
                
                stmt = (
                    select(DocumentChunk)
                    .where(DocumentChunk.workspace_id == self.workspace_id)
                    .where(ts_vector.op("@@")(ts_query))
                    .order_by(func.ts_rank(ts_vector, ts_query).desc())
                    .limit(k)
                )
                result = await db.execute(stmt)
                chunks = result.scalars().all()
                
                return [
                    {
                        "content": chunk.content,
                        "metadata": chunk.chunk_metadata or {}
                    }
                    for chunk in chunks
                ]
        except Exception as e:
            logger.error(f"Postgres full-text search failed: {e}")
            return []
