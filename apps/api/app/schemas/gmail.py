from datetime import datetime

from pydantic import BaseModel


class GmailConnectResponse(BaseModel):
    authorization_url: str
    expires_in: int
    scopes: list[str]


class GmailStatusResponse(BaseModel):
    connected: bool
    gmail_email: str | None = None
    sync_status: str | None = None
    token_expiry: datetime | None = None
    last_synced_at: datetime | None = None
    scopes: list[str]
