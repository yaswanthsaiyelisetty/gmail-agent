from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.ai_draft import AiDraft
from app.models.ticket import Ticket


@dataclass(slots=True)
class AiDraftRepository:
    session: AsyncSession

    async def list_for_ticket(self, ticket_id: UUID, *, limit: int = 10) -> list[AiDraft]:
        result = await self.session.execute(
            select(AiDraft)
            .where(AiDraft.ticket_id == ticket_id)
            .order_by(desc(AiDraft.created_at))
            .limit(limit)
        )
        return list(result.scalars().all())

    async def list_for_workspace_ticket(
        self,
        workspace_id: UUID,
        ticket_id: UUID,
        *,
        limit: int = 10,
    ) -> list[AiDraft]:
        result = await self.session.execute(
            select(AiDraft)
            .join(Ticket, AiDraft.ticket_id == Ticket.id)
            .where(Ticket.workspace_id == workspace_id, AiDraft.ticket_id == ticket_id)
            .order_by(desc(AiDraft.created_at))
            .limit(limit)
        )
        return list(result.scalars().all())

    async def latest_for_ticket(self, ticket_id: UUID) -> AiDraft | None:
        result = await self.session.execute(
            select(AiDraft)
            .where(AiDraft.ticket_id == ticket_id)
            .order_by(desc(AiDraft.created_at))
            .limit(1)
        )
        return result.scalar_one_or_none()

    def add(self, draft: AiDraft) -> None:
        self.session.add(draft)
