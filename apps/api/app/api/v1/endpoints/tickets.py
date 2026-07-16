from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import desc, select

from app.api.deps import CurrentUserDep, SessionDep, SettingsDep
from app.models.email import Email
from app.models.ticket import Ticket, TicketStatus
from app.schemas.reply import SendReplyRequest, SentReplyResponse
from app.schemas.ticket import TicketStatusUpdate, TicketWithEmailResponse
from app.services.gmail_reply import GmailReplyError, GmailReplyService

router = APIRouter()


@router.get("", response_model=list[TicketWithEmailResponse])
async def list_tickets(
    current_user: CurrentUserDep,
    session: SessionDep,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    ticket_status: str | None = Query(default=None, alias="status"),
) -> list[TicketWithEmailResponse]:
    workspace_id = _require_workspace_id(current_user)

    statement = (
        select(Ticket, Email)
        .join(Email, Ticket.email_id == Email.id)
        .where(Ticket.workspace_id == workspace_id)
        .order_by(desc(Ticket.created_at))
        .limit(limit)
    )
    if ticket_status is not None:
        statement = statement.where(Ticket.status == ticket_status)

    result = await session.execute(statement)
    return [_ticket_with_email_response(ticket, email) for ticket, email in result.all()]


@router.get("/{ticket_id}", response_model=TicketWithEmailResponse)
async def get_ticket(
    ticket_id: UUID,
    current_user: CurrentUserDep,
    session: SessionDep,
) -> TicketWithEmailResponse:
    workspace_id = _require_workspace_id(current_user)
    result = await session.execute(
        select(Ticket, Email)
        .join(Email, Ticket.email_id == Email.id)
        .where(Ticket.workspace_id == workspace_id, Ticket.id == ticket_id)
    )
    row = result.one_or_none()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found.")
    ticket, email = row
    return _ticket_with_email_response(ticket, email)


@router.put("/{ticket_id}/status", response_model=TicketWithEmailResponse)
async def update_ticket_status(
    ticket_id: UUID,
    payload: TicketStatusUpdate,
    current_user: CurrentUserDep,
    session: SessionDep,
) -> TicketWithEmailResponse:
    workspace_id = _require_workspace_id(current_user)
    allowed_statuses = {ticket_status.value for ticket_status in TicketStatus}
    if payload.status not in allowed_statuses:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Status must be one of: {', '.join(sorted(allowed_statuses))}.",
        )

    result = await session.execute(
        select(Ticket, Email)
        .join(Email, Ticket.email_id == Email.id)
        .where(Ticket.workspace_id == workspace_id, Ticket.id == ticket_id)
    )
    row = result.one_or_none()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found.")

    ticket, email = row
    ticket.status = payload.status
    await session.commit()
    await session.refresh(ticket)
    return _ticket_with_email_response(ticket, email)


@router.post("/{ticket_id}/send-reply", response_model=SentReplyResponse)
async def send_ticket_reply(
    ticket_id: UUID,
    payload: SendReplyRequest,
    current_user: CurrentUserDep,
    session: SessionDep,
    settings: SettingsDep,
) -> SentReplyResponse:
    _require_workspace_id(current_user)
    try:
        sent_reply = await GmailReplyService(session, settings).send_reply(
            user=current_user,
            ticket_id=ticket_id,
            final_body=payload.final_body,
        )
        return SentReplyResponse.model_validate(sent_reply)
    except GmailReplyError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


def _require_workspace_id(current_user: CurrentUserDep) -> UUID:
    if current_user.workspace_id is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Create a workspace before using tickets.",
        )
    return current_user.workspace_id


def _ticket_with_email_response(ticket: Ticket, email: Email) -> TicketWithEmailResponse:
    return TicketWithEmailResponse(
        id=ticket.id,
        workspace_id=ticket.workspace_id,
        email_id=ticket.email_id,
        customer_email=ticket.customer_email,
        status=ticket.status,
        intent=ticket.intent,
        secondary_intent=ticket.secondary_intent,
        sentiment=ticket.sentiment,
        urgency=ticket.urgency,
        confidence_score=ticket.confidence_score,
        escalation_required=ticket.escalation_required,
        escalation_reason=ticket.escalation_reason,
        assigned_to=ticket.assigned_to,
        ai_summary=ticket.ai_summary,
        internal_note=ticket.internal_note,
        created_at=ticket.created_at,
        updated_at=ticket.updated_at,
        subject=email.subject,
        sender_name=email.sender_name,
        sender_email=email.sender_email,
        snippet=email.snippet,
        body_text=email.body_text,
        received_at=email.received_at,
    )
