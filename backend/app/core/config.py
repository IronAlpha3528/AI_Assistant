from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache
import os
from dotenv import load_dotenv

load_dotenv(".env")
load_dotenv("../.env")

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=[".env", "../.env"],  # look in backend/ then project root
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # ── App ──────────────────────────────────────────────────────────────────
    APP_NAME: str = "Enterprise AI Knowledge Assistant"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = True
    # ── Auth ─────────────────────────────────────────────────────────────────
    SECRET_KEY: str = "supersecretkey-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7 # 7 days

    # ── Google Gemini ────────────────────────────────────────────────────────
    GOOGLE_API_KEY: str = ""  # Required for LLM calls; set in .env
    GEMINI_MODEL: str = "gemini-3.1-pro"
    EMBEDDING_MODEL: str = "models/text-embedding-004"

    # ── Tavily Web Search ────────────────────────────────────────────────────
    TAVILY_API_KEY: str = ""

    # ── PostgreSQL ───────────────────────────────────────────────────────────
    DATABASE_URL: str = "postgresql+asyncpg://postgres:password@localhost:5432/ai_assistant_db"

    # ── ChromaDB ─────────────────────────────────────────────────────────────
    CHROMA_PERSIST_PATH: str = os.path.join(BASE_DIR, "chroma_data")

    # ── File Upload ───────────────────────────────────────────────────────────
    UPLOAD_DIR: str = os.path.join(BASE_DIR, "uploads")
    MAX_UPLOAD_SIZE_MB: int = 50

    # ── RAG / Retrieval ───────────────────────────────────────────────────────
    CHUNK_SIZE: int = 1000
    CHUNK_OVERLAP: int = 200
    RETRIEVAL_TOP_K: int = 20       # initial retrieval pool
    RERANK_TOP_N: int = 5           # chunks sent to LLM after reranking
    RERANKER_MODEL: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"

    # ── LangSmith ─────────────────────────────────────────────────────────────
    LANGCHAIN_TRACING_V2: bool = False
    LANGCHAIN_API_KEY: str = ""
    LANGCHAIN_PROJECT: str = "ai-assistant"


@lru_cache
def get_settings() -> Settings:
    return Settings()
