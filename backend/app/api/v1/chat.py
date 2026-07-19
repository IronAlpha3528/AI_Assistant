import json
from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from langchain_core.messages import HumanMessage
import uuid

from app.schemas.chat import ChatRequest
from app.services.agent.graph import get_compiled_graph

router = APIRouter(tags=["Chat"])

@router.post("/chat")
async def chat_stream(req: ChatRequest):
    """
    Stream a chat response using LangGraph agent and RAG, with persistent memory.
    """
    # Build initial state
    # Notice we don't need to pass history if the checkpointer loads it, but for now we append the new message
    initial_state = {
        "workspace_id": req.workspace_id,
        "query": req.message,
        "messages": [HumanMessage(content=req.message)],
        "use_web_search": req.use_web_search,
    }

    config = {"configurable": {"thread_id": req.conversation_id or str(uuid.uuid4())}}

    async def event_generator():
        agent_graph = get_compiled_graph()
        
        # Use astream_events to catch token-by-token streaming
        async for event in agent_graph.astream_events(initial_state, config=config, version="v2"):
            # Stream text chunks as the LLM generates them
            if event["event"] == "on_chat_model_stream":
                chunk = event["data"].get("chunk")
                if chunk and hasattr(chunk, "content") and chunk.content:
                    payload = {"type": "chunk", "content": chunk.content}
                    yield f"data: {json.dumps(payload)}\n\n"
                    
            # Send citations when the generate node completely finishes
            elif event["event"] == "on_chain_end" and event.get("name") == "generate":
                output = event["data"].get("output")
                if output and isinstance(output, dict) and "citations" in output:
                    citations = output["citations"]
                    if citations:
                        payload = {
                            "type": "citations",
                            "citations": [c.model_dump() if hasattr(c, "model_dump") else c for c in citations]
                        }
                        yield f"data: {json.dumps(payload)}\n\n"
                        
        yield "data: [DONE]\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")
