from __future__ import annotations

from datetime import date

from pydantic import BaseModel, Field


class AnalyticsOverview(BaseModel):
    total_emails_synced: int
    total_tickets: int
    new_tickets: int
    pending_review: int
    drafts_ready: int
    sent_replies: int
    escalated_tickets: int
    resolved_tickets: int
    average_response_time_minutes: float | None
    ai_confidence_average: float | None
    ai_drafts_count: int


class AnalyticsBucket(BaseModel):
    label: str
    count: int
    percentage: float = Field(ge=0, le=100)


class AnalyticsTimePoint(BaseModel):
    date: date
    count: int


class ResponseTimePoint(BaseModel):
    date: date
    average_minutes: float


class EscalationAnalytics(BaseModel):
    total: int
    critical_or_high: int
    by_day: list[AnalyticsTimePoint]
    reasons: list[AnalyticsBucket]
