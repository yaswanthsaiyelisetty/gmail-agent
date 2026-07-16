from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.gmail_connection import GmailConnection


@dataclass(slots=True)
class GmailConnectionRepository:
    session: AsyncSession

    async def get_by_workspace(self, workspace_id: UUID) -> GmailConnection | None:
        result = await self.session.execute(
            select(GmailConnection).where(GmailConnection.workspace_id == workspace_id)
        )
        return result.scalar_one_or_none()

    def add(self, connection: GmailConnection) -> None:
        self.session.add(connection)
