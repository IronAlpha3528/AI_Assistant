import json
import uuid
import asyncio
import logging
from fastapi import HTTPException
from langchain_core.messages import HumanMessage
from typing import AsyncGenerator
from langchain_core.runnables import RunnableConfig

from app.schemas.chat import ChatRequest
from app.services.agent.graph import get_compiled_graph
from app.services.agent.memory import get_checkpointer

logger = logging.getLogger(__name__)

async def stream_chat(req: ChatRequest) -> AsyncGenerator[str, None]:
    thread_id = req.conversation_id or str(uuid.uuid4())
    config: RunnableConfig = {"configurable": {"thread_id": thread_id}}

    # IDOR Check: Ensure conversation belongs to the requested workspace
    if req.conversation_id:
        checkpointer = get_checkpointer()
        existing_state = await checkpointer.aget_tuple(config)
        if existing_state and existing_state.checkpoint:
            saved_workspace_id = existing_state.checkpoint.get("channel_values", {}).get("workspace_id")
            if saved_workspace_id and saved_workspace_id != req.workspace_id:
                raise HTTPException(status_code=403, detail="Forbidden: conversation belongs to a different workspace")

    # Build initial state
    initial_state = {
        "workspace_id": req.workspace_id,
        "query": req.message,
        "messages": [HumanMessage(content=req.message)],
        "use_web_search": req.use_web_search,
    }

    try:
        agent_graph = get_compiled_graph()
        
        # Send conversation_id so frontend can maintain the thread
        meta_payload = {"type": "metadata", "conversation_id": thread_id}
        yield f"data: {json.dumps(meta_payload)}\n\n"
        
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
    except asyncio.CancelledError:
        # Handle client disconnect cleanly and avoid leaking background tasks
        raise
    except Exception as e:
        logger.exception("Stream error occurred")
        payload = {"type": "chunk", "content": "\\n\\n[Server Error]: An unexpected error occurred while generating the response."}
        yield f"data: {json.dumps(payload)}\\n\\n"
        yield "data: [DONE]\\n\\n"
