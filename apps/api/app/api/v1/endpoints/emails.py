from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, status

from app.api.deps import CurrentUserDep, SessionDep
from app.repositories.emails import EmailRepository
from app.schemas.email import EmailResponse

router = APIRouter()


@router.get("", response_model=list[EmailResponse])
async def list_emails(
    current_user: CurrentUserDep,
    session: SessionDep,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> list[EmailResponse]:
    if current_user.workspace_id is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Create a workspace before listing emails.",
        )

    emails = await EmailRepository(session).list_for_workspace(
        current_user.workspace_id,
        limit=limit,
    )
    return [EmailResponse.model_validate(email) for email in emails]


@router.get("/{email_id}", response_model=EmailResponse)
async def get_email(
    email_id: UUID,
    current_user: CurrentUserDep,
    session: SessionDep,
) -> EmailResponse:
    if current_user.workspace_id is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Create a workspace before reading emails.",
        )

    email = await EmailRepository(session).get_for_workspace(current_user.workspace_id, email_id)
    if email is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Email not found.")
    return EmailResponse.model_validate(email)
