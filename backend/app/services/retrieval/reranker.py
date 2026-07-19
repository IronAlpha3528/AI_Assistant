"""
reranker.py

Local cross-encoder re-ranking using sentence-transformers.
Takes a list of candidate docs and scores each against the query,
returning only the top-k by cross-encoder relevance.
"""
import logging
from sentence_transformers import CrossEncoder

logger = logging.getLogger(__name__)

_MODEL_NAME = "cross-encoder/ms-marco-MiniLM-L-6-v2"
_reranker: CrossEncoder | None = None


def _get_reranker() -> CrossEncoder:
    global _reranker
    if _reranker is None:
        logger.info(f"Loading cross-encoder model: {_MODEL_NAME}")
        _reranker = CrossEncoder(_MODEL_NAME)
    return _reranker


def rerank(query: str, docs: list[dict], top_k: int = 5) -> list[dict]:
    """
    Re-rank docs by cross-encoder score against query.
    Each doc is expected to have a 'content' key.
    Returns top_k docs sorted by descending relevance.
    """
    if not docs:
        return []

    try:
        model = _get_reranker()
        pairs = [(query, doc.get("content", "")) for doc in docs]
        scores = model.predict(pairs)

        scored = sorted(zip(scores, docs), key=lambda x: x[0], reverse=True)
        return [doc for _, doc in scored[:top_k]]

    except Exception as e:
        logger.error(f"Re-ranking failed, returning original order: {e}")
        return docs[:top_k]
