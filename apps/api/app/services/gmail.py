from __future__ import annotations

import base64
import hashlib
import hmac
import json
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any, cast
from urllib.parse import urlencode
from uuid import UUID

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.encryption import TokenCipher
from app.models.gmail_connection import GmailConnection, GmailConnectionStatus
from app.models.user import User
from app.repositories.gmail_connections import GmailConnectionRepository
from app.schemas.gmail import GmailConnectResponse, GmailStatusResponse

GOOGLE_AUTHORIZATION_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"  # noqa: S105
GMAIL_PROFILE_URL = "https://gmail.googleapis.com/gmail/v1/users/me/profile"
OAUTH_STATE_EXPIRES_SECONDS = 10 * 60


class MissingGoogleOAuthSettingsError(Exception):
    """Raised when Google OAuth client settings are not configured."""


class UserWorkspaceRequiredError(Exception):
    """Raised when a user tries to connect Gmail before creating a workspace."""


class InvalidOAuthStateError(Exception):
    """Raised when an OAuth callback state is invalid or expired."""


class GmailOAuthExchangeError(Exception):
    """Raised when Google rejects the OAuth code or profile request."""


@dataclass(frozen=True, slots=True)
class OAuthState:
    user_id: UUID
    workspace_id: UUID
    expires_at: datetime


@dataclass(slots=True)
class GmailOAuthService:
    session: AsyncSession
    settings: Settings

    def build_authorization_url(self, user: User) -> GmailConnectResponse:
        validate_google_oauth_settings(self.settings)
        if user.workspace_id is None:
            raise UserWorkspaceRequiredError

        state = create_oauth_state(
            user_id=user.id,
            workspace_id=user.workspace_id,
            secret_key=self.settings.jwt_secret_key,
        )
        query = urlencode(
            {
                "client_id": self.settings.google_oauth_client_id,
                "redirect_uri": self.settings.google_oauth_redirect_uri,
                "response_type": "code",
                "scope": " ".join(self.settings.gmail_oauth_scopes),
                "access_type": "offline",
                "prompt": "consent",
                "include_granted_scopes": "true",
                "state": state,
            }
        )
        return GmailConnectResponse(
            authorization_url=f"{GOOGLE_AUTHORIZATION_URL}?{query}",
            expires_in=OAUTH_STATE_EXPIRES_SECONDS,
            scopes=self.settings.gmail_oauth_scopes,
        )

    async def complete_callback(self, *, code: str, state: str) -> GmailConnection:
        validate_google_oauth_settings(self.settings)
        oauth_state = decode_oauth_state(state, secret_key=self.settings.jwt_secret_key)
        token_payload = await self._exchange_code_for_tokens(code)
        access_token = _require_string(token_payload, "access_token")
        expires_in = int(token_payload.get("expires_in", 3600))
        refresh_token = token_payload.get("refresh_token")
        if refresh_token is not None and not isinstance(refresh_token, str):
            raise GmailOAuthExchangeError("Google returned an invalid refresh token.")

        gmail_email = await self._fetch_gmail_email(access_token)
        return await self._upsert_connection(
            oauth_state=oauth_state,
            gmail_email=gmail_email,
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=expires_in,
        )

    async def get_status(self, user: User) -> GmailStatusResponse:
        if user.workspace_id is None:
            return GmailStatusResponse(connected=False, scopes=self.settings.gmail_oauth_scopes)

        connection = await GmailConnectionRepository(self.session).get_by_workspace(
            user.workspace_id
        )
        if connection is None:
            return GmailStatusResponse(connected=False, scopes=self.settings.gmail_oauth_scopes)

        return GmailStatusResponse(
            connected=connection.sync_status == GmailConnectionStatus.CONNECTED.value,
            gmail_email=connection.gmail_email,
            sync_status=connection.sync_status,
            token_expiry=connection.token_expiry,
            last_synced_at=connection.last_synced_at,
            scopes=self.settings.gmail_oauth_scopes,
        )

    async def disconnect(self, user: User) -> GmailStatusResponse:
        if user.workspace_id is None:
            return GmailStatusResponse(connected=False, scopes=self.settings.gmail_oauth_scopes)

        connection = await GmailConnectionRepository(self.session).get_by_workspace(
            user.workspace_id
        )
        if connection is None:
            return GmailStatusResponse(connected=False, scopes=self.settings.gmail_oauth_scopes)

        connection.access_token_encrypted = None
        connection.refresh_token_encrypted = None
        connection.token_expiry = None
        connection.sync_status = GmailConnectionStatus.DISCONNECTED.value
        await self.session.commit()
        await self.session.refresh(connection)
        return await self.get_status(user)

    async def _exchange_code_for_tokens(self, code: str) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.post(
                GOOGLE_TOKEN_URL,
                data={
                    "code": code,
                    "client_id": self.settings.google_oauth_client_id,
                    "client_secret": self.settings.google_oauth_client_secret,
                    "redirect_uri": self.settings.google_oauth_redirect_uri,
                    "grant_type": "authorization_code",
                },
            )

        if response.status_code >= 400:
            raise GmailOAuthExchangeError("Google rejected the OAuth authorization code.")
        return cast(dict[str, Any], response.json())

    async def _fetch_gmail_email(self, access_token: str) -> str:
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.get(
                GMAIL_PROFILE_URL,
                headers={"Authorization": f"Bearer {access_token}"},
            )

        if response.status_code >= 400:
            raise GmailOAuthExchangeError("Could not read Gmail profile.")

        payload = cast(dict[str, Any], response.json())
        return _require_string(payload, "emailAddress").lower()

    async def _upsert_connection(
        self,
        *,
        oauth_state: OAuthState,
        gmail_email: str,
        access_token: str,
        refresh_token: str | None,
        expires_in: int,
    ) -> GmailConnection:
        cipher = TokenCipher(self.settings.token_encryption_secret)
        repo = GmailConnectionRepository(self.session)
        connection = await repo.get_by_workspace(oauth_state.workspace_id)
        token_expiry = datetime.now(UTC) + timedelta(seconds=expires_in)

        encrypted_refresh_token = (
            cipher.encrypt(refresh_token)
            if refresh_token is not None
            else connection.refresh_token_encrypted
            if connection is not None
            else None
        )

        if connection is None:
            connection = GmailConnection(
                workspace_id=oauth_state.workspace_id,
                user_id=oauth_state.user_id,
                gmail_email=gmail_email,
            )
            repo.add(connection)

        connection.user_id = oauth_state.user_id
        connection.gmail_email = gmail_email
        connection.access_token_encrypted = cipher.encrypt(access_token)
        connection.refresh_token_encrypted = encrypted_refresh_token
        connection.token_expiry = token_expiry
        connection.sync_status = GmailConnectionStatus.CONNECTED.value

        await self.session.commit()
        await self.session.refresh(connection)
        return connection


def validate_google_oauth_settings(settings: Settings) -> None:
    if not settings.google_oauth_client_id or not settings.google_oauth_client_secret:
        raise MissingGoogleOAuthSettingsError


def create_oauth_state(*, user_id: UUID, workspace_id: UUID, secret_key: str) -> str:
    issued_at = datetime.now(UTC)
    payload: dict[str, Any] = {
        "sub": str(user_id),
        "workspace_id": str(workspace_id),
        "iat": int(issued_at.timestamp()),
        "exp": int((issued_at + timedelta(seconds=OAUTH_STATE_EXPIRES_SECONDS)).timestamp()),
    }
    encoded_payload = _base64url_encode(_json_bytes(payload))
    signature = _sign(encoded_payload, secret_key=secret_key)
    return f"{encoded_payload}.{signature}"


def decode_oauth_state(state: str, *, secret_key: str) -> OAuthState:
    try:
        encoded_payload, encoded_signature = state.split(".", maxsplit=1)
        expected_signature = _sign(encoded_payload, secret_key=secret_key)
        if not hmac.compare_digest(encoded_signature, expected_signature):
            raise InvalidOAuthStateError

        payload = cast(dict[str, Any], json.loads(_base64url_decode(encoded_payload)))
        expires_at = datetime.fromtimestamp(int(payload["exp"]), UTC)
        if expires_at <= datetime.now(UTC):
            raise InvalidOAuthStateError

        return OAuthState(
            user_id=UUID(str(payload["sub"])),
            workspace_id=UUID(str(payload["workspace_id"])),
            expires_at=expires_at,
        )
    except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
        raise InvalidOAuthStateError from exc


def build_gmail_redirect_url(settings: Settings, *, status: str) -> str:
    return f"{settings.web_app_url.rstrip('/')}/gmail?{urlencode({'status': status})}"


def _require_string(payload: dict[str, Any], key: str) -> str:
    value = payload.get(key)
    if not isinstance(value, str) or not value:
        raise GmailOAuthExchangeError(f"Google response did not include {key}.")
    return value


def _sign(value: str, *, secret_key: str) -> str:
    digest = hmac.new(secret_key.encode("utf-8"), value.encode("utf-8"), hashlib.sha256).digest()
    return _base64url_encode(digest)


def _json_bytes(value: dict[str, Any]) -> bytes:
    return json.dumps(value, separators=(",", ":"), sort_keys=True).encode("utf-8")


def _base64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _base64url_decode(value: str) -> bytes:
    padding = "=" * (-len(value) % 4)
    return base64.urlsafe_b64decode(f"{value}{padding}")
