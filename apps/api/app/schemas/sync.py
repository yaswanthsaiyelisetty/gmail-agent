from pydantic import BaseModel, Field


class GmailSyncRequest(BaseModel):
    max_results: int = Field(default=10, ge=1, le=50)
    query: str = Field(default="in:inbox newer_than:30d", min_length=1, max_length=500)


class GmailSyncResponse(BaseModel):
    fetched: int
    created_emails: int
    created_tickets: int
    skipped_existing: int
    errors: list[str]
