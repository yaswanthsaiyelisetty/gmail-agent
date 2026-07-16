from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.email import Email


@dataclass(slots=True)
class EmailRepository:
    session: AsyncSession

    async def get_by_gmail_message_id(self, gmail_message_id: str) -> Email | None:
        result = await self.session.execute(
            select(Email).where(Email.gmail_message_id == gmail_message_id)
        )
        return result.scalar_one_or_none()

    async def list_for_workspace(self, workspace_id: UUID, *, limit: int = 50) -> list[Email]:
        result = await self.session.execute(
            select(Email)
            .where(Email.workspace_id == workspace_id)
            .order_by(desc(Email.received_at))
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_for_workspace(self, workspace_id: UUID, email_id: UUID) -> Email | None:
        result = await self.session.execute(
            select(Email).where(Email.workspace_id == workspace_id, Email.id == email_id)
        )
        return result.scalar_one_or_none()

    def add(self, email: Email) -> None:
        self.session.add(email)
