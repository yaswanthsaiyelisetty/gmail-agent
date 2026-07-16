from __future__ import annotations

import base64
from dataclasses import dataclass
from email.message import EmailMessage
from typing import Any, cast
from uuid import UUID

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.models.email import Email
from app.models.gmail_connection import GmailConnection, GmailConnectionStatus
from app.models.sent_reply import SentReply
from app.models.ticket import Ticket, TicketStatus
from app.models.user import User
from app.services.gmail_sync import GmailSyncService, GmailTokenRefreshError

GMAIL_SEND_URL = "https://gmail.googleapis.com/gmail/v1/users/me/messages/send"


class GmailReplyError(Exception):
    """Raised when a Gmail reply cannot be sent."""


@dataclass(slots=True)
class GmailReplyService:
    session: AsyncSession
    settings: Settings

    async def send_reply(
        self,
        *,
        user: User,
        ticket_id: UUID,
        final_body: str,
    ) -> SentReply:
        if user.workspace_id is None:
            raise GmailReplyError("Create a workspace before sending replies.")

        ticket, email, connection = await self._load_context(
            workspace_id=user.workspace_id,
            ticket_id=ticket_id,
        )
        if connection.sync_status != GmailConnectionStatus.CONNECTED.value:
            raise GmailReplyError("Gmail is not connected.")

        try:
            gmail_sync = GmailSyncService(self.session, self.settings)
            access_token = await gmail_sync._get_valid_access_token(connection)
        except GmailTokenRefreshError as exc:
            raise GmailReplyError("Could not refresh Gmail access.") from exc

        raw_message = build_reply_raw_message(
            from_email=connection.gmail_email,
            to_email=ticket.customer_email,
            subject=email.subject,
            body=final_body,
            original_message_id=email.rfc_message_id,
        )
        payload = await self._send_raw_message(
            access_token=access_token,
            raw_message=raw_message,
            thread_id=email.gmail_thread_id,
        )

        sent_reply = SentReply(
            ticket_id=ticket.id,
            sent_by=user.id,
            final_body=final_body,
            gmail_message_id=_require_string(payload, "id"),
            gmail_thread_id=str(payload.get("threadId") or email.gmail_thread_id),
        )
        ticket.status = TicketStatus.SENT.value
        self.session.add(sent_reply)
        await self.session.commit()
        await self.session.refresh(sent_reply)
        return sent_reply

    async def _load_context(
        self,
        *,
        workspace_id: UUID,
        ticket_id: UUID,
    ) -> tuple[Ticket, Email, GmailConnection]:
        result = await self.session.execute(
            select(Ticket, Email, GmailConnection)
            .join(Email, Ticket.email_id == Email.id)
            .join(GmailConnection, Email.gmail_connection_id == GmailConnection.id)
            .where(Ticket.workspace_id == workspace_id, Ticket.id == ticket_id)
        )
        row = result.one_or_none()
        if row is None:
            raise GmailReplyError("Ticket not found.")
        ticket, email, connection = row
        return ticket, email, connection

    async def _send_raw_message(
        self,
        *,
        access_token: str,
        raw_message: str,
        thread_id: str,
    ) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(
                GMAIL_SEND_URL,
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "Accept": "application/json",
                    "Content-Type": "application/json",
                },
                json={"raw": raw_message, "threadId": thread_id},
            )
        if response.status_code >= 400:
            raise GmailReplyError(f"Gmail send failed with status {response.status_code}.")
        return cast(dict[str, Any], response.json())


def build_reply_raw_message(
    *,
    from_email: str,
    to_email: str,
    subject: str,
    body: str,
    original_message_id: str | None,
) -> str:
    message = EmailMessage()
    message.set_content(body)
    message["To"] = to_email
    message["From"] = from_email
    message["Subject"] = _reply_subject(subject)
    if original_message_id:
        message["In-Reply-To"] = original_message_id
        message["References"] = original_message_id
    return base64.urlsafe_b64encode(message.as_bytes()).decode()


def _reply_subject(subject: str) -> str:
    stripped = subject.strip() or "(No subject)"
    if stripped.lower().startswith("re:"):
        return stripped
    return f"Re: {stripped}"


def _require_string(payload: dict[str, Any], key: str) -> str:
    value = payload.get(key)
    if not isinstance(value, str) or not value:
        raise GmailReplyError(f"Gmail send response missing {key}.")
    return value
