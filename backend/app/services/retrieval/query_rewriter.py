"""
query_rewriter.py

Uses the LLM to rewrite and expand the user's query into 2-3 search
variants, improving recall in both the vector store and BM25 indexes.
"""
import logging
import json
from langchain_core.prompts import ChatPromptTemplate
from app.services.llm import get_llm

logger = logging.getLogger(__name__)

_REWRITE_PROMPT = ChatPromptTemplate.from_messages([
    ("system",
     "You are a search query optimization assistant. "
     "Given the user's question, generate {n} alternative search queries that "
     "will help retrieve the most relevant documents from a knowledge base. "
     "Return ONLY a valid JSON array of strings with no explanation or markdown. "
     "Example: [\"query one\", \"query two\", \"query three\"]"),
    ("human", "Original question: {question}")
])


async def rewrite_query(query: str, n: int = 3) -> list[str]:
    """
    Rewrite the query into n alternative search variants.
    Falls back to the original query on any error.
    """
    try:
        llm = get_llm(streaming=False)
        chain = _REWRITE_PROMPT | llm
        result = await chain.ainvoke({"question": query, "n": n})

        # result.content is str | list[str | dict] — extract text safely
        content = result.content
        if isinstance(content, list):
            raw = " ".join(c if isinstance(c, str) else str(c) for c in content)
        else:
            raw = content
        raw = raw.strip()

        # Strip markdown fences if the model wraps the output
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
            raw = raw.strip()

        parsed = json.loads(raw)
        if isinstance(parsed, list) and parsed and all(isinstance(v, str) for v in parsed):
            logger.info(f"Query rewritten into {len(parsed)} variants")
            return parsed

    except Exception as e:
        logger.warning(f"Query rewriting failed, using original query: {e}")

    return [query]
