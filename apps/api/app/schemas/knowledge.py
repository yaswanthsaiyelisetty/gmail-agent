from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class KnowledgeDocumentCreate(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    content_text: str = Field(min_length=20, max_length=250_000)
    category: str | None = Field(default=None, max_length=120)


class KnowledgeDocumentUpload(BaseModel):
    file_name: str = Field(min_length=1, max_length=500)
    content_base64: str = Field(min_length=1, max_length=8_000_000)
    title: str | None = Field(default=None, max_length=300)
    category: str | None = Field(default=None, max_length=120)


class KnowledgeDocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    workspace_id: UUID
    title: str
    file_name: str | None
    file_url: str | None
    content_text: str
    category: str | None
    status: str
    created_at: datetime
    updated_at: datetime
    chunk_count: int = 0


class KnowledgeSearchRequest(BaseModel):
    query: str = Field(min_length=2, max_length=2000)
    limit: int = Field(default=5, ge=1, le=10)


class KnowledgeChunkResponse(BaseModel):
    id: UUID
    document_id: UUID
    document_title: str
    chunk_text: str
    similarity: float
    metadata: dict[str, str | int | float | bool | None]


class KnowledgeCreateResponse(BaseModel):
    document: KnowledgeDocumentResponse
    chunk_count: int
