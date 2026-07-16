from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class TicketResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    workspace_id: UUID
    email_id: UUID
    customer_email: str
    status: str
    intent: str | None
    secondary_intent: str | None
    sentiment: str | None
    urgency: str | None
    confidence_score: float | None
    escalation_required: bool
    escalation_reason: str | None
    assigned_to: UUID | None
    ai_summary: str | None
    internal_note: str | None
    created_at: datetime
    updated_at: datetime


class TicketWithEmailResponse(TicketResponse):
    subject: str
    sender_name: str | None
    sender_email: str
    snippet: str | None
    body_text: str | None
    received_at: datetime


class TicketStatusUpdate(BaseModel):
    status: str
