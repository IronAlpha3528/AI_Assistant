"""
web_search.py

Tavily web search tool for the LangGraph agent.
Only invoked when the router decides a query cannot be answered from
local documents (route == "web").
"""
import logging
import os
from langchain_tavily import TavilySearch

logger = logging.getLogger(__name__)

def get_web_search_tool(max_results: int = 5):
    """
    Returns a configured TavilySearch tool.
    Requires TAVILY_API_KEY to be present in the environment.
    """
    api_key = os.getenv("TAVILY_API_KEY")
    if not api_key:
        raise RuntimeError(
            "TAVILY_API_KEY is not set. Add it to your .env file to enable web search."
        )
    return TavilySearch(max_results=max_results)


async def run_web_search(query: str, max_results: int = 5) -> list[dict]:
    """
    Run a Tavily web search and return a normalized list of result dicts.
    Each item has: title, url, content, source_type.
    """
    try:
        tool = get_web_search_tool(max_results=max_results)
        raw = await tool.ainvoke({"query": query})
        results = []
        # TavilySearch returns a list of dicts with keys: url, content, title, score
        if isinstance(raw, list):
            for item in raw:
                results.append({
                    "title": item.get("title", ""),
                    "url": item.get("url", ""),
                    "content": item.get("content", ""),
                    "source_type": "web",
                })
        elif isinstance(raw, str):
            # Older versions return a plain string
            results.append({"title": "Web Result", "url": "", "content": raw, "source_type": "web"})
        logger.info(f"Web search returned {len(results)} results for query: {query!r}")
        return results
    except Exception as e:
        logger.error(f"Web search failed: {e}")
        return []
