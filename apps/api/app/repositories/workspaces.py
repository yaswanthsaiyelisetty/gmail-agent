from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.workspace import Workspace


@dataclass(slots=True)
class WorkspaceDataRepository:
    session: AsyncSession

    async def get(self, workspace_id: UUID) -> Workspace | None:
        result = await self.session.execute(select(Workspace).where(Workspace.id == workspace_id))
        return result.scalar_one_or_none()

    def add(self, workspace: Workspace) -> None:
        self.session.add(workspace)
