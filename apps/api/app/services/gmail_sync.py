from __future__ import annotations

import base64
import html
import re
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from email.utils import parseaddr, parsedate_to_datetime
from typing import Any, cast

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.encryption import TokenCipher
from app.models.email import Email
from app.models.gmail_connection import GmailConnection, GmailConnectionStatus
from app.models.ticket import Ticket, TicketStatus
from app.models.user import User
from app.repositories.emails import EmailRepository
from app.repositories.gmail_connections import GmailConnectionRepository
from app.repositories.tickets import TicketRepository
from app.schemas.sync import GmailSyncResponse
from app.services.gmail import GOOGLE_TOKEN_URL

GMAIL_MESSAGES_URL = "https://gmail.googleapis.com/gmail/v1/users/me/messages"


class GmailNotConnectedError(Exception):
    """Raised when a workspace has no active Gmail connection."""


class GmailTokenRefreshError(Exception):
    """Raised when Gmail access cannot be refreshed."""


@dataclass(frozen=True, slots=True)
class ParsedGmailMessage:
    gmail_message_id: str
    gmail_thread_id: str
    sender_name: str | None
    sender_email: str
    rfc_message_id: str | None
    subject: str
    snippet: str | None
    body_text: str | None
    body_html: str | None
    received_at: datetime
    is_read: bool
    has_attachments: bool


@dataclass(slots=True)
class GmailSyncService:
    session: AsyncSession
    settings: Settings

    async def sync_recent_messages(
        self,
        *,
        user: User,
        max_results: int,
        query: str,
    ) -> GmailSyncResponse:
        if user.workspace_id is None:
            raise GmailNotConnectedError

        connection = await GmailConnectionRepository(self.session).get_by_workspace(
            user.workspace_id
        )
        if connection is None or connection.sync_status != GmailConnectionStatus.CONNECTED.value:
            raise GmailNotConnectedError

        access_token = await self._get_valid_access_token(connection)
        message_ids = await self._list_message_ids(
            access_token=access_token,
            max_results=max_results,
            query=query,
        )

        email_repo = EmailRepository(self.session)
        ticket_repo = TicketRepository(self.session)
        created_emails = 0
        created_tickets = 0
        skipped_existing = 0
        errors: list[str] = []

        for gmail_message_id in message_ids:
            existing_email = await email_repo.get_by_gmail_message_id(gmail_message_id)
            if existing_email is not None:
                skipped_existing += 1
                continue

            try:
                payload = await self._get_message(
                    access_token=access_token,
                    message_id=gmail_message_id,
                )
                parsed_message = parse_gmail_message(payload)
            except (httpx.HTTPError, KeyError, TypeError, ValueError) as exc:
                errors.append(
                    f"Could not sync Gmail message {gmail_message_id}: {type(exc).__name__}"
                )
                continue

            email_record = Email(
                workspace_id=connection.workspace_id,
                gmail_connection_id=connection.id,
                gmail_message_id=parsed_message.gmail_message_id,
                gmail_thread_id=parsed_message.gmail_thread_id,
                sender_name=parsed_message.sender_name,
                sender_email=parsed_message.sender_email,
                rfc_message_id=parsed_message.rfc_message_id,
                subject=parsed_message.subject,
                snippet=parsed_message.snippet,
                body_text=parsed_message.body_text,
                body_html=parsed_message.body_html,
                received_at=parsed_message.received_at,
                is_read=parsed_message.is_read,
                has_attachments=parsed_message.has_attachments,
            )
            email_repo.add(email_record)
            await self.session.flush()
            created_emails += 1

            ticket = Ticket(
                workspace_id=connection.workspace_id,
                email_id=email_record.id,
                customer_email=parsed_message.sender_email,
                status=TicketStatus.NEW.value,
                intent="general_enquiry",
                sentiment=None,
                urgency="medium" if not parsed_message.is_read else "low",
                escalation_required=False,
            )
            ticket_repo.add(ticket)
            created_tickets += 1

        connection.last_synced_at = datetime.now(UTC)
        await self.session.commit()

        return GmailSyncResponse(
            fetched=len(message_ids),
            created_emails=created_emails,
            created_tickets=created_tickets,
            skipped_existing=skipped_existing,
            errors=errors,
        )

    async def _get_valid_access_token(self, connection: GmailConnection) -> str:
        cipher = TokenCipher(self.settings.token_encryption_secret)
        now = datetime.now(UTC)
        if (
            connection.access_token_encrypted
            and connection.token_expiry is not None
            and connection.token_expiry > now + timedelta(seconds=60)
        ):
            return cipher.decrypt(connection.access_token_encrypted)

        if not connection.refresh_token_encrypted:
            connection.sync_status = GmailConnectionStatus.ERROR.value
            await self.session.commit()
            raise GmailTokenRefreshError

        refresh_token = cipher.decrypt(connection.refresh_token_encrypted)
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.post(
                GOOGLE_TOKEN_URL,
                data={
                    "client_id": self.settings.google_oauth_client_id,
                    "client_secret": self.settings.google_oauth_client_secret,
                    "refresh_token": refresh_token,
                    "grant_type": "refresh_token",
                },
            )

        if response.status_code >= 400:
            connection.sync_status = GmailConnectionStatus.ERROR.value
            await self.session.commit()
            raise GmailTokenRefreshError

        payload = cast(dict[str, Any], response.json())
        access_token = _require_string(payload, "access_token")
        expires_in = int(payload.get("expires_in", 3600))
        connection.access_token_encrypted = cipher.encrypt(access_token)
        connection.token_expiry = datetime.now(UTC) + timedelta(seconds=expires_in)
        connection.sync_status = GmailConnectionStatus.CONNECTED.value
        await self.session.commit()
        await self.session.refresh(connection)
        return access_token

    async def _list_message_ids(
        self,
        *,
        access_token: str,
        max_results: int,
        query: str,
    ) -> list[str]:
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.get(
                GMAIL_MESSAGES_URL,
                headers={"Authorization": f"Bearer {access_token}"},
                params={
                    "maxResults": max_results,
                    "q": query,
                    "includeSpamTrash": "false",
                },
            )
            response.raise_for_status()

        payload = cast(dict[str, Any], response.json())
        messages = payload.get("messages", [])
        if not isinstance(messages, list):
            return []
        return [
            str(message["id"])
            for message in messages
            if isinstance(message, dict) and "id" in message
        ]

    async def _get_message(self, *, access_token: str, message_id: str) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.get(
                f"{GMAIL_MESSAGES_URL}/{message_id}",
                headers={"Authorization": f"Bearer {access_token}"},
                params={"format": "full"},
            )
            response.raise_for_status()
        return cast(dict[str, Any], response.json())


def parse_gmail_message(payload: dict[str, Any]) -> ParsedGmailMessage:
    message_payload = _require_dict(payload, "payload")
    headers = message_payload.get("headers", [])
    subject = _get_header(headers, "Subject") or "(No subject)"
    sender_name, sender_email = parseaddr(_get_header(headers, "From") or "")
    sender_email = sender_email.lower() or "unknown@example.com"
    received_at = _get_received_at(payload, headers)
    label_ids = payload.get("labelIds", [])
    body_text, body_html = _extract_message_bodies(message_payload)

    return ParsedGmailMessage(
        gmail_message_id=_require_string(payload, "id"),
        gmail_thread_id=_require_string(payload, "threadId"),
        sender_name=sender_name or None,
        sender_email=sender_email,
        rfc_message_id=_get_header(headers, "Message-ID"),
        subject=subject,
        snippet=_optional_string(payload, "snippet"),
        body_text=body_text or _html_to_text(body_html or ""),
        body_html=body_html,
        received_at=received_at,
        is_read="UNREAD" not in label_ids if isinstance(label_ids, list) else True,
        has_attachments=_has_attachments(message_payload),
    )


def _get_received_at(payload: dict[str, Any], headers: Any) -> datetime:
    internal_date = payload.get("internalDate")
    if isinstance(internal_date, str) and internal_date.isdigit():
        return datetime.fromtimestamp(int(internal_date) / 1000, UTC)

    date_header = _get_header(headers, "Date")
    if date_header:
        parsed = parsedate_to_datetime(date_header)
        if parsed.tzinfo is None:
            return parsed.replace(tzinfo=UTC)
        return parsed.astimezone(UTC)

    return datetime.now(UTC)


def _extract_message_bodies(payload: dict[str, Any]) -> tuple[str | None, str | None]:
    text_parts: list[str] = []
    html_parts: list[str] = []

    def visit(part: dict[str, Any]) -> None:
        mime_type = str(part.get("mimeType", ""))
        body = part.get("body")
        if isinstance(body, dict) and isinstance(body.get("data"), str):
            decoded = _decode_gmail_body(body["data"])
            if mime_type == "text/plain":
                text_parts.append(decoded)
            elif mime_type == "text/html":
                html_parts.append(decoded)

        parts = part.get("parts", [])
        if isinstance(parts, list):
            for child in parts:
                if isinstance(child, dict):
                    visit(child)

    visit(payload)
    text_body = "\n\n".join(part.strip() for part in text_parts if part.strip()) or None
    html_body = "\n\n".join(part.strip() for part in html_parts if part.strip()) or None
    return text_body, html_body


def _has_attachments(payload: dict[str, Any]) -> bool:
    filename = payload.get("filename")
    body = payload.get("body")
    if (
        isinstance(filename, str)
        and filename
        and isinstance(body, dict)
        and body.get("attachmentId")
    ):
        return True

    parts = payload.get("parts", [])
    if isinstance(parts, list):
        return any(_has_attachments(part) for part in parts if isinstance(part, dict))
    return False


def _get_header(headers: Any, name: str) -> str | None:
    if not isinstance(headers, list):
        return None
    for header in headers:
        if (
            isinstance(header, dict)
            and str(header.get("name", "")).lower() == name.lower()
            and isinstance(header.get("value"), str)
        ):
            return str(header["value"])
    return None


def _decode_gmail_body(value: str) -> str:
    padding = "=" * (-len(value) % 4)
    return base64.urlsafe_b64decode(f"{value}{padding}").decode("utf-8", errors="replace")


def _html_to_text(value: str) -> str:
    without_scripts = re.sub(r"(?is)<(script|style).*?>.*?</\1>", "", value)
    with_breaks = re.sub(r"(?i)<br\s*/?>|</p>|</div>", "\n", without_scripts)
    without_tags = re.sub(r"<[^>]+>", " ", with_breaks)
    compacted = re.sub(r"[ \t]+", " ", without_tags)
    compacted = re.sub(r"\n\s*\n+", "\n\n", compacted)
    return html.unescape(compacted).strip()


def _require_dict(payload: dict[str, Any], key: str) -> dict[str, Any]:
    value = payload.get(key)
    if not isinstance(value, dict):
        raise ValueError(f"Gmail message missing {key}.")
    return value


def _require_string(payload: dict[str, Any], key: str) -> str:
    value = payload.get(key)
    if not isinstance(value, str) or not value:
        raise ValueError(f"Gmail message missing {key}.")
    return value


def _optional_string(payload: dict[str, Any], key: str) -> str | None:
    value = payload.get(key)
    return value if isinstance(value, str) else None
