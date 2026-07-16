from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class EmailResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    workspace_id: UUID
    gmail_connection_id: UUID
    gmail_message_id: str
    gmail_thread_id: str
    sender_name: str | None
    sender_email: str
    subject: str
    snippet: str | None
    body_text: str | None
    body_html: str | None
    received_at: datetime
    is_read: bool
    has_attachments: bool
    created_at: datetime
    updated_at: datetime
