import logging
from app.core.chroma import get_or_create_collection

logger = logging.getLogger(__name__)

class Retriever:
    def __init__(self, workspace_id: str):
        self.workspace_id = workspace_id
        self.collection = get_or_create_collection(workspace_id)

    def retrieve(self, query: str, n_results: int = 5) -> dict:
        """
        Query the ChromaDB collection for the given workspace.
        """
        try:
            results = self.collection.query(
                query_texts=[query],
                n_results=n_results
            )

            d = results.get("documents", [[]])[0] if results.get("documents") else []
            md = results.get("metadatas", [[]])[0] if results.get("metadatas") else []

            return {
                "documents": d,
                "metadata": md
            }
        except Exception as e:
            logger.error(f"Error in document retrieval: {e}")
            return {"documents": [], "metadata": []}
