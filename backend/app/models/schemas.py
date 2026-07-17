"""Pydantic request/response models for the API."""

from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    role: str  # "user" | "assistant"
    content: str


class Source(BaseModel):
    """A manual excerpt that supported an answer."""

    source: str
    page: int | None = None
    snippet: str
    score: float | None = None


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1)
    top_k: int | None = None
    history: list[ChatMessage] = Field(default_factory=list)


class ChatResponse(BaseModel):
    answer: str
    sources: list[Source] = Field(default_factory=list)


class DocumentInfo(BaseModel):
    source: str
    chunks: int
    pages: int | None = None


class DocumentList(BaseModel):
    documents: list[DocumentInfo] = Field(default_factory=list)
    total_chunks: int = 0


class IngestResult(BaseModel):
    source: str
    chunks_added: int
    pages: int
    message: str


class HealthResponse(BaseModel):
    status: str
    llm_configured: bool
    model: str
    documents: int
    chunks: int
