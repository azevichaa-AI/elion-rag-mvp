from pydantic import BaseModel, Field, HttpUrl


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1)
    session_id: str | None = None


class SourceLink(BaseModel):
    title: str
    url: str
    score: float | None = None


class AttachedFile(BaseModel):
    id: int | str
    title: str
    url: str
    mime_type: str = "application/octet-stream"


class ActionButton(BaseModel):
    title: str
    url: str


class ChatCard(BaseModel):
    text_summary: str
    source_links: list[SourceLink] = []
    attached_files: list[AttachedFile] = []
    call_to_action: list[ActionButton] = []
    confidence: float
    intent_name: str = "general"
    needs_clarification: bool = False
    clarification_question: str | None = None
    used_fallback: bool = False


class IngestUrlRequest(BaseModel):
    url: str
    source_group: str = "web"
    max_chunks: int = 30


class IngestSitemapRequest(BaseModel):
    sitemap_url: str
    source_group: str = "web"
    limit: int = 20


class ManagedFileCreate(BaseModel):
    intent_name: str
    title: str
    file_url: str
    mime_type: str = "application/octet-stream"


class ActionLinkCreate(BaseModel):
    intent_name: str
    title: str
    url: str
