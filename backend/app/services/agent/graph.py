"""
graph.py  –  LangGraph StateGraph (Phase 4 + 5 upgraded)

Node pipeline:
  [query_rewrite] → [router] → [retrieve] OR [web_search] → [generate]

Phase 4 features:
  • Query rewriting with LLM (2-3 search variants)
  • Hybrid retrieval: ChromaDB vector + BM25 keyword
  • Local cross-encoder re-ranking (top-5)

Phase 5 features:
  • Tavily web search fallback when route == "web"
  • Source type distinguished per citation (document | web)
"""
import logging
from typing import Literal
from langgraph.graph import StateGraph, END
from langchain_core.messages import SystemMessage
from app.services.agent.state import AgentState
from app.services.llm import get_llm
from app.services.retrieval.query_rewriter import rewrite_query
from app.services.retrieval.hybrid_retriever import HybridRetriever
from app.services.agent.tools.web_search import run_web_search
from app.schemas.chat import Citation

logger = logging.getLogger(__name__)

# ── Prompts ───────────────────────────────────────────────────────────────────

_DOC_SYSTEM_PROMPT = """\
You are an Enterprise AI Knowledge Assistant. Answer the user's question using
ONLY the retrieved document excerpts provided in the CONTEXT section below.
If the answer cannot be found in the context, say so clearly instead of guessing.
Always cite which document you drew information from.

CONTEXT:
{context}
"""

_WEB_SYSTEM_PROMPT = """\
You are an Enterprise AI Knowledge Assistant with access to live web search results.
Answer the user's question using the web search results in the CONTEXT section below.
Cite the source URL where relevant.

CONTEXT:
{context}
"""

_DIRECT_SYSTEM_PROMPT = """\
You are an Enterprise AI Knowledge Assistant. Answer the user's question using
your general knowledge. Be concise and accurate.
"""

# ── Router ────────────────────────────────────────────────────────────────────

_ROUTE_PROMPT = """\
You are a query router for an enterprise knowledge assistant.
Classify the user's question into exactly one of these routes:
  - "docs"   -> the question is about specific documents or internal knowledge
  - "web"    -> the question requires current events, external facts, or live data
  - "direct" -> a simple greeting, math, or general question with no need for retrieval

Reply with ONLY one word: docs, web, or direct. No punctuation. No explanation.

Question: {question}
"""

RouteValue = Literal["docs", "web", "direct"]
_VALID_ROUTES: set[str] = {"docs", "web", "direct"}


async def router_node(state: AgentState) -> dict:
    """Decide the retrieval route: docs | web | direct."""
    use_web = state.get("use_web_search", False)
    query = state.get("rewritten_query") or state.get("query", "")

    route: RouteValue = "docs"  # safe default
    try:
        llm = get_llm(streaming=False)
        result = await llm.ainvoke(_ROUTE_PROMPT.format(question=query))

        # result.content is str | list[str | dict] — extract text safely
        content = result.content
        if isinstance(content, list):
            raw = " ".join(c if isinstance(c, str) else str(c) for c in content)
        else:
            raw = content
        raw = raw.strip().lower()

        if raw in _VALID_ROUTES:
            route = raw  # type: ignore[assignment]
        # Downgrade web -> docs when web search is disabled
        if route == "web" and not use_web:
            route = "docs"
    except Exception as e:
        logger.warning(f"Router failed, defaulting to 'docs': {e}")

    logger.info(f"Route decided: {route}")
    return {"route": route}

# ── Query Rewrite ─────────────────────────────────────────────────────────────


async def query_rewrite_node(state: AgentState) -> dict:
    """Rewrite the query into multiple search variants."""
    raw_query = state.get("query") or state["messages"][-1].content
    query: str = raw_query if isinstance(raw_query, str) else str(raw_query)
    variants = await rewrite_query(query, n=3)
    return {
        "query": query,
        "rewritten_query": variants[0],
        "query_variants": variants,
    }

# ── Document Retrieval ────────────────────────────────────────────────────────


async def retrieve_node(state: AgentState) -> dict:
    """Hybrid retrieval: vector + BM25 + cross-encoder re-ranking."""
    workspace_id = state.get("workspace_id") or ""
    raw_variants = state.get("query_variants")
    fallback = state.get("rewritten_query") or state.get("query", "")
    variants: list[str] = raw_variants if isinstance(raw_variants, list) else [fallback]

    if not workspace_id:
        return {"retrieved_docs": []}

    retriever = HybridRetriever(workspace_id)
    docs = retriever.retrieve(variants)
    logger.info(f"Hybrid retrieval returned {len(docs)} docs")
    return {"retrieved_docs": docs}

# ── Web Search ────────────────────────────────────────────────────────────────


async def web_search_node(state: AgentState) -> dict:
    """Call Tavily to perform a live web search."""
    query = state.get("rewritten_query") or state.get("query", "")
    results = await run_web_search(query)
    return {"web_results": results}

# ── Generate ──────────────────────────────────────────────────────────────────


async def generate_node(state: AgentState) -> dict:
    """Generate the final answer from retrieved context."""
    route = state.get("route") or "docs"
    context_str = ""
    citations: list[Citation] = []

    if route == "web":
        web_results: list[dict] = state.get("web_results") or []
        for i, r in enumerate(web_results):
            context_str += f"--- Web Result {i+1}: {r.get('title', '')} ---\n"
            context_str += f"URL: {r.get('url', '')}\n"
            context_str += f"{r.get('content', '')}\n\n"
            citations.append(Citation(
                document_id=str(r.get("url", i)),
                document_name=str(r.get("title", f"Web Result {i+1}")),
                excerpt=str(r.get("content", ""))[:200] + "...",
                source_type="web",
            ))
        sys_prompt = _WEB_SYSTEM_PROMPT.format(context=context_str)

    elif route == "direct":
        sys_prompt = _DIRECT_SYSTEM_PROMPT

    else:  # "docs"
        docs: list[dict] = state.get("retrieved_docs") or []
        for i, doc in enumerate(docs):
            content = str(doc.get("content", ""))
            meta: dict = doc.get("metadata") or {}
            name = str(meta.get("filename") or meta.get("name") or f"Document {i+1}")
            context_str += f"--- {name} ---\n{content}\n\n"
            citations.append(Citation(
                document_id=str(meta.get("document_id") or meta.get("id", i)),
                document_name=name,
                excerpt=content[:200] + "...",
                source_type="document",
            ))
        sys_prompt = _DOC_SYSTEM_PROMPT.format(context=context_str)

    # Prevent infinite memory leaks by taking only the last 10 messages (5 conversation turns)
    recent_messages = list(state["messages"])[-10:]
    messages = [SystemMessage(content=sys_prompt)] + recent_messages
    llm = get_llm(streaming=True)  # Enable streaming for this node
    response = await llm.ainvoke(messages)

    return {
        "final_answer": response.content,
        "citations": citations,
        "messages": [response],
    }

# ── Conditional edge helper ───────────────────────────────────────────────────


def _route_edge(state: AgentState) -> str:
    return str(state.get("route") or "docs")

# ── Build the graph ───────────────────────────────────────────────────────────

workflow: StateGraph = StateGraph(AgentState)  # type: ignore[type-arg]

workflow.add_node("query_rewrite", query_rewrite_node)
workflow.add_node("router", router_node)
workflow.add_node("retrieve", retrieve_node)
workflow.add_node("web_search", web_search_node)
workflow.add_node("generate", generate_node)

workflow.set_entry_point("query_rewrite")
workflow.add_edge("query_rewrite", "router")

workflow.add_conditional_edges(
    "router",
    _route_edge,
    {
        "docs": "retrieve",
        "web": "web_search",
        "direct": "generate",
    },
)

workflow.add_edge("retrieve", "generate")
workflow.add_edge("web_search", "generate")
workflow.add_edge("generate", END)

from app.services.agent.memory import get_checkpointer

def get_compiled_graph():
    """Returns the compiled LangGraph workflow with the Postgres checkpointer attached."""
    checkpointer = get_checkpointer()
    return workflow.compile(checkpointer=checkpointer)
