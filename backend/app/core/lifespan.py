import os
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.core.config import get_settings
from app.core.database import engine
from app.core.chroma import get_chroma_client
from app.services.agent.memory import setup_memory, close_memory

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Handles startup and shutdown events for the FastAPI application.
    - Startup : ensure upload/chroma directories exist, warm up ChromaDB client, start checkpointer pool
    - Shutdown: dispose SQLAlchemy engine connection pool and checkpointer pool
    """
    # ── Startup ──────────────────────────────────────────────────────────────
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    os.makedirs(settings.CHROMA_PERSIST_PATH, exist_ok=True)

    # Warm up ChromaDB (opens the persistent storage)
    get_chroma_client()
    print(f"[OK] ChromaDB ready at: {settings.CHROMA_PERSIST_PATH}")
    print(f"[OK] Upload directory  : {settings.UPLOAD_DIR}")
    
    # Initialize LangGraph Checkpointer
    await setup_memory()

    yield  # ←── application runs here

    # ── Shutdown ─────────────────────────────────────────────────────────────
    await close_memory()
    await engine.dispose()
    print("[OK] Database connections closed.")
