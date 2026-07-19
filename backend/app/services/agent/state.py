from typing import TypedDict, Literal, Annotated
from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages
from app.schemas.chat import Citation

class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages] # Full conversation history
    query: str                          # Original user query
    rewritten_query: str                # LLM-rewritten query (for advanced retrieval)
    query_variants: list[str]           # All query variants from rewriter
    retrieved_docs: list[dict]          # RAG chunks with metadata
    web_results: list[dict]             # Web search results (if used)
    final_answer: str                   # Generated response
    citations: list[Citation]           # Source citations
    route: Literal["docs", "web", "direct"] # Route taken
    workspace_id: str                   # The current workspace ID
    use_web_search: bool                # Whether Tavily web search is allowed
