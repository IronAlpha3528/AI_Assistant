from datetime import datetime
from pydantic import BaseModel, Field


class DocumentResponse(BaseModel):
    id: str
    workspace_id: str
    filename: str
    original_filename: str
    file_type: str
    source_url: str | None
    status: str
    chunk_count: int
    error_message: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class DocumentListResponse(BaseModel):
    documents: list[DocumentResponse]
    total: int


class URLIngestRequest(BaseModel):
    url: str = Field(..., description="Website URL to ingest")
    title: str | None = Field(None, description="Optional title override")
