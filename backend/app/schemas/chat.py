from pydantic import BaseModel, Field


class Citation(BaseModel):
    document_id: str
    document_name: str
    excerpt: str
    source_type: str = "document"  # document | web


class ChatRequest(BaseModel):
    workspace_id: str = Field(..., description="Workspace to search documents in")
    conversation_id: str | None = Field(None, description="Existing conversation ID (for memory)")
    message: str = Field(..., min_length=1, description="User message")
    use_web_search: bool = Field(False, description="Allow Tavily web search fallback")


class ChatResponse(BaseModel):
    conversation_id: str
    message_id: str
    content: str
    citations: list[Citation] = []
    route_used: str = "direct"   # docs | web | direct


class ConversationResponse(BaseModel):
    id: str
    workspace_id: str
    title: str

    model_config = {"from_attributes": True}


class MessageResponse(BaseModel):
    id: str
    conversation_id: str
    role: str
    content: str
    citations: list[Citation] | None = None

    model_config = {"from_attributes": True}
