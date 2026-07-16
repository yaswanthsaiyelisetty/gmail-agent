from dataclasses import dataclass
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession


@dataclass(slots=True)
class WorkspaceRepository:
    """Base for repositories that must always operate inside one workspace."""

    session: AsyncSession
    workspace_id: UUID
