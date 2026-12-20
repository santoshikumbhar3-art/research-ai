from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field

DocStatus = Literal["processing", "ready", "failed"]


class Document(BaseModel):
    id: str
    filename: str
    status: DocStatus
    error: Optional[str] = None
    pages: int = 0
    chunks: int = 0
    size_bytes: int = 0
    created_at: str


class Citation(BaseModel):
    n: int
    document_id: str
    filename: str
    page: int
    snippet: str
    score: float


class Latency(BaseModel):
    rewrite_ms: float = 0
    retrieval_ms: float = 0
    generation_ms: float = 0
    total_ms: float = 0


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    conversation_id: Optional[str] = None
    document_ids: Optional[list[str]] = Field(default=None, max_length=50)


class ChatResponse(BaseModel):
    conversation_id: str
    answer: str
    supported: bool
    citations: list[Citation]
    rewritten_query: str
    latency: Latency


class Message(BaseModel):
    role: Literal["user", "assistant"]
    content: str
    meta: dict = {}
    created_at: str


class ConversationSummary(BaseModel):
    id: str
    title: str
    updated_at: str


class Conversation(ConversationSummary):
    messages: list[Message]


class Stats(BaseModel):
    documents: int
    ready: int
    chunks: int
    conversations: int
    mode: str
    auth_mode: str
