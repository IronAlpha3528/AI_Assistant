import json
import uuid
import asyncio
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from langchain_core.messages import HumanMessage

from app.schemas.chat import ChatRequest
from app.services.chat_service import stream_chat

router = APIRouter(tags=["Chat"])

@router.post("/chat")
async def chat_stream(req: ChatRequest):
    """
    Stream a chat response using LangGraph agent and RAG, with persistent memory.
    """
    return StreamingResponse(stream_chat(req), media_type="text/event-stream")
