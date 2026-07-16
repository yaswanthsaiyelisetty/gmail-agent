from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from typing import cast
from uuid import UUID

from sqlalchemy import Select, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql.elements import ColumnElement

from app.models.ai_draft import AiDraft
from app.models.email import Email
from app.models.sent_reply import SentReply
from app.models.ticket import Ticket, TicketStatus
from app.schemas.analytics import (
    AnalyticsBucket,
    AnalyticsOverview,
    AnalyticsTimePoint,
    EscalationAnalytics,
    ResponseTimePoint,
)


@dataclass(slots=True)
class AnalyticsService:
    session: AsyncSession

    async def overview(self, workspace_id: UUID) -> AnalyticsOverview:
        pending_statuses = [
            TicketStatus.PROCESSING.value,
            TicketStatus.DRAFT_READY.value,
            TicketStatus.WAITING_FOR_REVIEW.value,
        ]
        resolved_statuses = [TicketStatus.RESOLVED.value, TicketStatus.CLOSED.value]

        response_minutes = func.extract("epoch", SentReply.sent_at - Email.received_at) / 60.0

        return AnalyticsOverview(
            total_emails_synced=await self._count(
                select(func.count()).select_from(Email).where(Email.workspace_id == workspace_id)
            ),
            total_tickets=await self._count(
                select(func.count()).select_from(Ticket).where(Ticket.workspace_id == workspace_id)
            ),
            new_tickets=await self._count(
                select(func.count())
                .select_from(Ticket)
                .where(Ticket.workspace_id == workspace_id, Ticket.status == TicketStatus.NEW.value)
            ),
            pending_review=await self._count(
                select(func.count())
                .select_from(Ticket)
                .where(Ticket.workspace_id == workspace_id, Ticket.status.in_(pending_statuses))
            ),
            drafts_ready=await self._count(
                select(func.count())
                .select_from(Ticket)
                .where(
                    Ticket.workspace_id == workspace_id,
                    Ticket.status == TicketStatus.DRAFT_READY.value,
                )
            ),
            sent_replies=await self._count(
                select(func.count())
                .select_from(SentReply)
                .join(Ticket, SentReply.ticket_id == Ticket.id)
                .where(Ticket.workspace_id == workspace_id)
            ),
            escalated_tickets=await self._count(
                self._escalated_ticket_count_statement(workspace_id)
            ),
            resolved_tickets=await self._count(
                select(func.count())
                .select_from(Ticket)
                .where(Ticket.workspace_id == workspace_id, Ticket.status.in_(resolved_statuses))
            ),
            average_response_time_minutes=await self._optional_float(
                select(func.avg(response_minutes))
                .select_from(SentReply)
                .join(Ticket, SentReply.ticket_id == Ticket.id)
                .join(Email, Ticket.email_id == Email.id)
                .where(Ticket.workspace_id == workspace_id)
            ),
            ai_confidence_average=await self._optional_float(
                select(func.avg(Ticket.confidence_score))
                .select_from(Ticket)
                .where(Ticket.workspace_id == workspace_id, Ticket.confidence_score.is_not(None))
            ),
            ai_drafts_count=await self._count(
                select(func.count())
                .select_from(AiDraft)
                .join(Ticket, AiDraft.ticket_id == Ticket.id)
                .where(Ticket.workspace_id == workspace_id)
            ),
        )

    async def intent_distribution(self, workspace_id: UUID) -> list[AnalyticsBucket]:
        return await self._distribution(
            select(Ticket.intent, func.count())
            .select_from(Ticket)
            .where(Ticket.workspace_id == workspace_id)
            .group_by(Ticket.intent)
            .order_by(func.count().desc()),
            empty_label="unclassified",
        )

    async def sentiment_distribution(self, workspace_id: UUID) -> list[AnalyticsBucket]:
        return await self._distribution(
            select(Ticket.sentiment, func.count())
            .select_from(Ticket)
            .where(Ticket.workspace_id == workspace_id)
            .group_by(Ticket.sentiment)
            .order_by(func.count().desc()),
            empty_label="unknown",
        )

    async def status_distribution(self, workspace_id: UUID) -> list[AnalyticsBucket]:
        statement = cast(
            Select[tuple[str | None, int]],
            select(Ticket.status, func.count())
            .select_from(Ticket)
            .where(Ticket.workspace_id == workspace_id)
            .group_by(Ticket.status)
            .order_by(func.count().desc()),
        )
        return await self._distribution(statement, empty_label="unknown")

    async def urgency_distribution(self, workspace_id: UUID) -> list[AnalyticsBucket]:
        return await self._distribution(
            select(Ticket.urgency, func.count())
            .select_from(Ticket)
            .where(Ticket.workspace_id == workspace_id)
            .group_by(Ticket.urgency)
            .order_by(func.count().desc()),
            empty_label="unknown",
        )

    async def email_volume(self, workspace_id: UUID, *, days: int = 14) -> list[AnalyticsTimePoint]:
        since = datetime.now(UTC) - timedelta(days=days - 1)
        rows = await self._date_counts(
            select(func.date(Email.received_at), func.count())
            .select_from(Email)
            .where(Email.workspace_id == workspace_id, Email.received_at >= since)
            .group_by(func.date(Email.received_at))
        )
        return _fill_daily_counts(rows, days=days)

    async def response_time_trend(
        self,
        workspace_id: UUID,
        *,
        days: int = 14,
    ) -> list[ResponseTimePoint]:
        since = datetime.now(UTC) - timedelta(days=days - 1)
        response_minutes = func.extract("epoch", SentReply.sent_at - Email.received_at) / 60.0
        result = await self.session.execute(
            select(func.date(SentReply.sent_at), func.avg(response_minutes))
            .select_from(SentReply)
            .join(Ticket, SentReply.ticket_id == Ticket.id)
            .join(Email, Ticket.email_id == Email.id)
            .where(Ticket.workspace_id == workspace_id, SentReply.sent_at >= since)
            .group_by(func.date(SentReply.sent_at))
            .order_by(func.date(SentReply.sent_at))
        )
        rows = cast(Sequence[tuple[date, float | None]], result.all())
        return [
            ResponseTimePoint(date=row_date, average_minutes=round(float(average or 0), 2))
            for row_date, average in rows
        ]

    async def escalations(self, workspace_id: UUID, *, days: int = 14) -> EscalationAnalytics:
        since = datetime.now(UTC) - timedelta(days=days - 1)
        escalation_filter = self._escalation_filter()

        by_day_rows = await self._date_counts(
            select(func.date(Ticket.updated_at), func.count())
            .select_from(Ticket)
            .where(
                Ticket.workspace_id == workspace_id,
                Ticket.updated_at >= since,
                escalation_filter,
            )
            .group_by(func.date(Ticket.updated_at))
        )
        reasons = await self._distribution(
            select(Ticket.escalation_reason, func.count())
            .select_from(Ticket)
            .where(Ticket.workspace_id == workspace_id, escalation_filter)
            .group_by(Ticket.escalation_reason)
            .order_by(func.count().desc())
            .limit(8),
            empty_label="No reason stored",
        )

        return EscalationAnalytics(
            total=await self._count(self._escalated_ticket_count_statement(workspace_id)),
            critical_or_high=await self._count(
                select(func.count())
                .select_from(Ticket)
                .where(
                    Ticket.workspace_id == workspace_id,
                    escalation_filter,
                    Ticket.urgency.in_(["critical", "high"]),
                )
            ),
            by_day=_fill_daily_counts(by_day_rows, days=days),
            reasons=reasons,
        )

    async def _count(self, statement: Select[tuple[int]]) -> int:
        value = await self.session.scalar(statement)
        return int(value or 0)

    async def _optional_float(self, statement: Select[tuple[float | None]]) -> float | None:
        value = await self.session.scalar(statement)
        if value is None:
            return None
        return round(float(value), 2)

    async def _distribution(
        self,
        statement: Select[tuple[str | None, int]],
        *,
        empty_label: str,
    ) -> list[AnalyticsBucket]:
        result = await self.session.execute(statement)
        rows = cast(Sequence[tuple[str | None, int]], result.all())
        total = sum(int(count) for _, count in rows)
        if total == 0:
            return []

        buckets: list[AnalyticsBucket] = []
        for raw_label, raw_count in rows:
            count = int(raw_count)
            label = (raw_label or empty_label).strip() if raw_label else empty_label
            buckets.append(
                AnalyticsBucket(
                    label=label,
                    count=count,
                    percentage=round((count / total) * 100, 1),
                )
            )
        return buckets

    async def _date_counts(self, statement: Select[tuple[date, int]]) -> dict[date, int]:
        result = await self.session.execute(statement)
        rows = cast(Sequence[tuple[date, int]], result.all())
        return {row_date: int(count) for row_date, count in rows}

    def _escalated_ticket_count_statement(self, workspace_id: UUID) -> Select[tuple[int]]:
        return (
            select(func.count())
            .select_from(Ticket)
            .where(Ticket.workspace_id == workspace_id, self._escalation_filter())
        )

    def _escalation_filter(self) -> ColumnElement[bool]:
        return or_(
            Ticket.escalation_required.is_(True),
            Ticket.status == TicketStatus.ESCALATED.value,
        )


def _fill_daily_counts(rows: dict[date, int], *, days: int) -> list[AnalyticsTimePoint]:
    today = datetime.now(UTC).date()
    start = today - timedelta(days=days - 1)
    return [
        AnalyticsTimePoint(
            date=start + timedelta(days=offset),
            count=rows.get(start + timedelta(days=offset), 0),
        )
        for offset in range(days)
    ]
