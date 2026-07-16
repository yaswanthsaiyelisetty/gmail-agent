from fastapi import APIRouter, HTTPException, status

from app.api.deps import CurrentUserDep, SessionDep
from app.schemas.workspace import WorkspaceCreate, WorkspaceResponse, WorkspaceUpdate
from app.services.workspaces import (
    WorkspaceAlreadyExistsError,
    WorkspaceNotFoundError,
    WorkspaceService,
)

router = APIRouter()


@router.post("", response_model=WorkspaceResponse, status_code=status.HTTP_201_CREATED)
async def create_workspace(
    payload: WorkspaceCreate,
    current_user: CurrentUserDep,
    session: SessionDep,
) -> WorkspaceResponse:
    service = WorkspaceService(session=session)
    try:
        workspace = await service.create_for_user(owner=current_user, payload=payload)
    except WorkspaceAlreadyExistsError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The current user already belongs to a workspace.",
        ) from exc
    return WorkspaceResponse.model_validate(workspace)


@router.get("/current", response_model=WorkspaceResponse)
async def get_current_workspace(
    current_user: CurrentUserDep,
    session: SessionDep,
) -> WorkspaceResponse:
    service = WorkspaceService(session=session)
    try:
        workspace = await service.get_current(current_user)
    except WorkspaceNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="The current user does not belong to a workspace yet.",
        ) from exc
    return WorkspaceResponse.model_validate(workspace)


@router.put("/current", response_model=WorkspaceResponse)
async def update_current_workspace(
    payload: WorkspaceUpdate,
    current_user: CurrentUserDep,
    session: SessionDep,
) -> WorkspaceResponse:
    service = WorkspaceService(session=session)
    try:
        workspace = await service.update_current(user=current_user, payload=payload)
    except WorkspaceNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="The current user does not belong to a workspace yet.",
        ) from exc
    return WorkspaceResponse.model_validate(workspace)
