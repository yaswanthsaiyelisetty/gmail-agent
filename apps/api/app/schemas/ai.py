from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.ticket import TicketWithEmailResponse


class AiDraftResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    ticket_id: UUID
    draft_body: str
    tone: str | None
    confidence_score: float | None
    model_used: str
    sources_used: list[dict[str, str]]
    created_at: datetime
    updated_at: datetime


class AiProcessResponse(BaseModel):
    ticket: TicketWithEmailResponse
    draft: AiDraftResponse


class GeminiEmailAnalysis(BaseModel):
    summary: str = Field(min_length=1, max_length=2000)
    language: str = Field(min_length=2, max_length=80)
    primary_intent: str = Field(min_length=1, max_length=80)
    secondary_intent: str | None = Field(default=None, max_length=80)
    intent_confidence: float = Field(ge=0, le=1)
    sentiment: str = Field(min_length=1, max_length=40)
    urgency: str = Field(min_length=1, max_length=40)
    escalation_required: bool
    escalation_reason: str | None = Field(default=None, max_length=2000)
    suggested_action: str = Field(min_length=1, max_length=2000)
    draft_reply: str = Field(min_length=1, max_length=8000)
    internal_note: str = Field(min_length=1, max_length=2000)
    confidence_score: float = Field(ge=0, le=1)
