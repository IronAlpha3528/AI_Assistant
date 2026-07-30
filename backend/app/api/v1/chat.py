import json
import uuid
import asyncio
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from langchain_core.messages import HumanMessage

from app.schemas.chat import ChatRequest
from app.services.chat_service import stream_chat
from app.core.limiter import limiter

router = APIRouter(tags=["Chat"])

@router.post("/chat")
@router.post("/chat/", include_in_schema=False)
@limiter.limit("10/minute")
async def chat_stream(request: Request, req: ChatRequest):
    """
    Stream a chat response using LangGraph agent and RAG, with persistent memory.
    """
    return StreamingResponse(stream_chat(req), media_type="text/event-stream")
