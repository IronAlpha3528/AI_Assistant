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
from rank_bm25 import BM25Okapi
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

    def retrieve(self, queries: list[str], final_k: int = _FINAL_K) -> list[dict]:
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

        # ── 2. BM25 pass over the same candidate pool ─────────────────
        if candidates:
            primary_query = queries[0]
            bm25_hits = self._bm25_search(primary_query, candidates, k=_BM25_K)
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

    def _bm25_search(self, query: str, corpus: list[dict], k: int) -> list[dict]:
        try:
            tokenized_corpus = [doc["content"].lower().split() for doc in corpus]
            bm25 = BM25Okapi(tokenized_corpus)
            tokenized_query = query.lower().split()
            scores = bm25.get_scores(tokenized_query)
            top_indices = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:k]
            return [corpus[i] for i in top_indices if scores[i] > 0]
        except Exception as e:
            logger.error(f"BM25 search failed: {e}")
            return []
