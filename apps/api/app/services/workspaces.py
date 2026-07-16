from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User, UserRole
from app.models.workspace import Workspace
from app.repositories.workspaces import WorkspaceDataRepository
from app.schemas.workspace import WorkspaceCreate, WorkspaceUpdate


class WorkspaceAlreadyExistsError(Exception):
    """Raised when a user tries to create a second workspace."""


class WorkspaceNotFoundError(Exception):
    """Raised when the current user does not belong to a workspace."""


@dataclass(slots=True)
class WorkspaceService:
    session: AsyncSession

    async def create_for_user(self, *, owner: User, payload: WorkspaceCreate) -> Workspace:
        if owner.workspace_id is not None:
            raise WorkspaceAlreadyExistsError

        workspaces = WorkspaceDataRepository(self.session)
        workspace = Workspace(
            name=payload.name.strip(),
            company_name=payload.company_name.strip(),
            brand_tone=payload.brand_tone.strip(),
            support_signature=payload.support_signature,
            default_language=payload.default_language.strip().lower(),
        )
        workspaces.add(workspace)
        await self.session.flush()

        owner.workspace_id = workspace.id
        owner.role = UserRole.ADMIN

        await self.session.commit()
        await self.session.refresh(workspace)
        await self.session.refresh(owner)
        return workspace

    async def get_current(self, user: User) -> Workspace:
        if user.workspace_id is None:
            raise WorkspaceNotFoundError

        workspace = await WorkspaceDataRepository(self.session).get(user.workspace_id)
        if workspace is None:
            raise WorkspaceNotFoundError
        return workspace

    async def update_current(self, *, user: User, payload: WorkspaceUpdate) -> Workspace:
        workspace = await self.get_current(user)
        update_data = payload.model_dump(exclude_unset=True)

        for field_name, value in update_data.items():
            if isinstance(value, str):
                value = value.strip()
                if field_name == "default_language":
                    value = value.lower()
            setattr(workspace, field_name, value)

        await self.session.commit()
        await self.session.refresh(workspace)
        return workspace
