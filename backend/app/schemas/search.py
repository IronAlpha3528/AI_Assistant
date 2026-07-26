from pydantic import BaseModel, Field
from typing import Any


class SearchHit(BaseModel):
    content: str = Field(..., description="The snippet text retrieved")
    metadata: dict[str, Any] = Field(default_factory=dict, description="Metadata such as source, page, document_id")


class SearchRequest(BaseModel):
    workspace_id: str = Field(..., description="Target workspace ID to search within")
    query: str = Field(..., min_length=1, description="Natural language search query")
    top_k: int = Field(5, ge=1, le=50, description="Number of top search results to return")


class SearchResponse(BaseModel):
    query_variants: list[str] = Field(default_factory=list, description="Generated search query variants")
    results: list[SearchHit] = Field(default_factory=list, description="Re-ranked document search hits")
    total: int = Field(0, description="Total number of hits returned")
