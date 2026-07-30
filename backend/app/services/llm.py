import os
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.embeddings import Embeddings
from app.core.config import get_settings

settings = get_settings()

def get_llm(model: str | None = None, streaming: bool = True) -> BaseChatModel:
    """
    Returns a configured LLM instance.
    """
    target_model = model or settings.GEMINI_MODEL
    return ChatGoogleGenerativeAI(
        model=target_model,
        streaming=streaming,
        api_key=settings.GOOGLE_API_KEY,
    )

def get_embeddings() -> Embeddings:
    """
    Returns a configured embeddings instance.
    """
    return GoogleGenerativeAIEmbeddings(
        model=settings.EMBEDDING_MODEL,
        api_key=settings.GOOGLE_API_KEY,
    )
