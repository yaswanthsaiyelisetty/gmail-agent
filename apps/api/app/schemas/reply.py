from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class SendReplyRequest(BaseModel):
    final_body: str = Field(min_length=1, max_length=50_000)


class SentReplyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    ticket_id: UUID
    sent_by: UUID | None
    final_body: str
    gmail_message_id: str
    gmail_thread_id: str
    sent_at: datetime
    created_at: datetime
    updated_at: datetime
