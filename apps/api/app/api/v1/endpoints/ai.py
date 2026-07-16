from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, status

from app.api.deps import CurrentUserDep, SessionDep, SettingsDep
from app.repositories.ai_drafts import AiDraftRepository
from app.schemas.ai import AiDraftResponse, AiProcessResponse
from app.services.ai_processing import AiProcessingService, TicketProcessingError
from app.services.gemini import GeminiConfigurationError, GeminiGenerationError

router = APIRouter()


@router.post("/process-ticket/{ticket_id}", response_model=AiProcessResponse)
async def process_ticket(
    ticket_id: UUID,
    current_user: CurrentUserDep,
    session: SessionDep,
    settings: SettingsDep,
) -> AiProcessResponse:
    workspace_id = _require_workspace_id(current_user)
    try:
        return await AiProcessingService(session, settings).process_ticket(
            workspace_id=workspace_id,
            ticket_id=ticket_id,
        )
    except GeminiConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Gemini API key is not configured.",
        ) from exc
    except GeminiGenerationError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc
    except TicketProcessingError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post("/generate-draft/{ticket_id}", response_model=AiProcessResponse)
async def generate_draft(
    ticket_id: UUID,
    current_user: CurrentUserDep,
    session: SessionDep,
    settings: SettingsDep,
) -> AiProcessResponse:
    return await process_ticket(ticket_id, current_user, session, settings)


@router.post("/regenerate-draft/{ticket_id}", response_model=AiProcessResponse)
async def regenerate_draft(
    ticket_id: UUID,
    current_user: CurrentUserDep,
    session: SessionDep,
    settings: SettingsDep,
) -> AiProcessResponse:
    return await process_ticket(ticket_id, current_user, session, settings)


@router.get("/tickets/{ticket_id}/drafts", response_model=list[AiDraftResponse])
async def list_ticket_drafts(
    ticket_id: UUID,
    current_user: CurrentUserDep,
    session: SessionDep,
    limit: Annotated[int, Query(ge=1, le=20)] = 5,
) -> list[AiDraftResponse]:
    workspace_id = _require_workspace_id(current_user)
    drafts = await AiDraftRepository(session).list_for_workspace_ticket(
        workspace_id,
        ticket_id,
        limit=limit,
    )
    return [AiDraftResponse.model_validate(draft) for draft in drafts]


def _require_workspace_id(current_user: CurrentUserDep) -> UUID:
    if current_user.workspace_id is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Create a workspace before using AI processing.",
        )
    return current_user.workspace_id
