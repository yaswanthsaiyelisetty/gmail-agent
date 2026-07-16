from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class WorkspaceCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    company_name: str = Field(min_length=2, max_length=160)
    brand_tone: str = Field(default="professional", min_length=2, max_length=40)
    support_signature: str | None = Field(default=None, max_length=2_000)
    default_language: str = Field(default="en", min_length=2, max_length=16)


class WorkspaceUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=160)
    company_name: str | None = Field(default=None, min_length=2, max_length=160)
    brand_tone: str | None = Field(default=None, min_length=2, max_length=40)
    support_signature: str | None = Field(default=None, max_length=2_000)
    default_language: str | None = Field(default=None, min_length=2, max_length=16)


class WorkspaceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    company_name: str
    brand_tone: str
    support_signature: str | None
    default_language: str
    created_at: datetime
    updated_at: datetime
