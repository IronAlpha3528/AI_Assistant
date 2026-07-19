import chromadb
from chromadb.api import ClientAPI

from app.core.config import get_settings

settings = get_settings()

_client: ClientAPI | None = None


def get_chroma_client() -> ClientAPI:
    """
    Returns a singleton persistent ChromaDB client.
    Data is stored at CHROMA_PERSIST_PATH from settings.
    """
    global _client
    if _client is None:
        _client = chromadb.PersistentClient(path=settings.CHROMA_PERSIST_PATH)
    return _client


def get_or_create_collection(workspace_id: str) -> chromadb.Collection:
    """
    Get or create a ChromaDB collection scoped to a workspace.
    Collection name format: workspace_{workspace_id}
    """
    client = get_chroma_client()
    collection_name = f"workspace_{workspace_id.replace('-', '_')}"
    return client.get_or_create_collection(
        name=collection_name,
        metadata={"hnsw:space": "cosine"},
    )


def delete_workspace_collection(workspace_id: str) -> None:
    """
    Deletes a ChromaDB collection scoped to a workspace if it exists.
    """
    client = get_chroma_client()
    collection_name = f"workspace_{workspace_id.replace('-', '_')}"
    try:
        client.delete_collection(name=collection_name)
    except Exception:
        # Collection might not exist if no documents were ever ingested
        pass
