import logging
from typing import AsyncGenerator
from contextlib import asynccontextmanager
from psycopg_pool import AsyncConnectionPool
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from app.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

# Convert SQLAlchemy asyncpg URL to standard postgres URL for psycopg
def _get_psycopg_url() -> str:
    url = settings.DATABASE_URL
    if url.startswith("postgresql+asyncpg://"):
        url = url.replace("postgresql+asyncpg://", "postgresql://", 1)
    return url

# Global connection pool
_pool: AsyncConnectionPool | None = None
_checkpointer: AsyncPostgresSaver | None = None

async def setup_memory() -> None:
    """Initialize the connection pool and run checkpointer table setup."""
    global _pool, _checkpointer
    
    url = _get_psycopg_url()
    logger.info("Initializing Postgres checkpointer pool...")
    
    # max_size allows multiple concurrent chat streams
    _pool = AsyncConnectionPool(
        conninfo=url,
        max_size=20,
        open=False,
        kwargs={
            "autocommit": True,
            "prepare_threshold": 0,
        }
    )
    
    # Wait for the pool to be ready
    await _pool.open()
    
    _checkpointer = AsyncPostgresSaver(_pool) # type: ignore
    
    # Create the checkpointer tables (checkpoints, checkpoint_writes, etc.) if they don't exist
    logger.info("Setting up LangGraph checkpointer tables...")
    await _checkpointer.setup()
    logger.info("LangGraph checkpointer is ready.")

async def close_memory() -> None:
    """Close the connection pool."""
    global _pool, _checkpointer
    if _pool:
        logger.info("Closing Postgres checkpointer pool...")
        await _pool.close()
        _pool = None
        _checkpointer = None

def get_checkpointer() -> AsyncPostgresSaver:
    """Retrieve the initialized checkpointer for LangGraph compilation/execution."""
    if _checkpointer is None:
        raise RuntimeError("Checkpointer has not been initialized. Call setup_memory() first.")
    return _checkpointer
