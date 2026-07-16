from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.ticket import Ticket


@dataclass(slots=True)
class TicketRepository:
    session: AsyncSession

    async def list_for_workspace(
        self,
        workspace_id: UUID,
        *,
        limit: int = 50,
        status: str | None = None,
    ) -> list[Ticket]:
        statement = select(Ticket).where(Ticket.workspace_id == workspace_id)
        if status:
            statement = statement.where(Ticket.status == status)

        result = await self.session.execute(
            statement.order_by(desc(Ticket.created_at)).limit(limit)
        )
        return list(result.scalars().all())

    async def get_for_workspace(self, workspace_id: UUID, ticket_id: UUID) -> Ticket | None:
        result = await self.session.execute(
            select(Ticket).where(Ticket.workspace_id == workspace_id, Ticket.id == ticket_id)
        )
        return result.scalar_one_or_none()

    def add(self, ticket: Ticket) -> None:
        self.session.add(ticket)
