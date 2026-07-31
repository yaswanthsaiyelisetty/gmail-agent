from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from email.message import EmailMessage
from urllib.parse import urlencode

import base64
import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.security import (
    create_access_token,
    generate_password_hash,
    generate_password_reset_token,
    hash_password_reset_token,
    verify_password,
)
from app.models.gmail_connection import GmailConnectionStatus
from app.models.password_reset_token import PasswordResetToken
from app.models.user import User, UserRole
from app.repositories.gmail_connections import GmailConnectionRepository
from app.repositories.password_reset_tokens import PasswordResetTokenRepository
from app.repositories.users import UserRepository
from app.schemas.auth import PasswordResetConfirm, PasswordResetRequest, UserCreate
from app.services.gmail_sync import GmailSyncService, GmailTokenRefreshError

GMAIL_SEND_URL = "https://gmail.googleapis.com/gmail/v1/users/me/messages/send"
PASSWORD_RESET_REQUEST_MESSAGE = (
    "If an account exists for that email, password reset instructions are ready."
)


class EmailAlreadyRegisteredError(Exception):
    """Raised when a signup email already belongs to a user."""


class InvalidCredentialsError(Exception):
    """Raised when login credentials are invalid."""


class InvalidPasswordResetTokenError(Exception):
    """Raised when a password reset token is missing, expired, used, or invalid."""


@dataclass(slots=True)
class AuthService:
    session: AsyncSession
    settings: Settings

    async def register_user(self, payload: UserCreate) -> User:
        users = UserRepository(self.session)
        existing_user = await users.get_by_email(payload.email)
        if existing_user is not None:
            raise EmailAlreadyRegisteredError

        user = User(
            name=payload.name.strip(),
            email=payload.email,
            password_hash=generate_password_hash(
                payload.password,
                iterations=self.settings.password_hash_iterations,
            ),
            role=UserRole.ADMIN,
        )
        users.add(user)
        await self.session.commit()
        await self.session.refresh(user)
        return user

    async def authenticate_user(self, *, email: str, password: str) -> User:
        users = UserRepository(self.session)
        user = await users.get_by_email(email)
        if user is None or not verify_password(password, user.password_hash):
            raise InvalidCredentialsError
        return user

    async def request_password_reset(
        self,
        payload: PasswordResetRequest,
        *,
        request_ip: str | None,
        user_agent: str | None,
    ) -> tuple[str, str | None]:
        users = UserRepository(self.session)
        user = await users.get_by_email(payload.email)
        if user is None:
            return PASSWORD_RESET_REQUEST_MESSAGE, None

        now = datetime.now(UTC)
        raw_token = generate_password_reset_token()
        token_hash = hash_password_reset_token(raw_token, secret_key=self.settings.jwt_secret_key)
        reset_url = build_password_reset_url(self.settings, token=raw_token)

        tokens = PasswordResetTokenRepository(self.session)
        await tokens.mark_active_tokens_used_for_user(user.id, used_at=now)
        tokens.add(
            PasswordResetToken(
                user_id=user.id,
                token_hash=token_hash,
                expires_at=now + timedelta(minutes=self.settings.password_reset_expires_minutes),
                request_ip=request_ip,
                user_agent=(user_agent or "")[:1000] or None,
            )
        )
        await self.session.commit()

        await self._try_send_password_reset_email(user=user, reset_url=reset_url)

        if self._should_return_debug_reset_link():
            return PASSWORD_RESET_REQUEST_MESSAGE, reset_url
        return PASSWORD_RESET_REQUEST_MESSAGE, None

    async def confirm_password_reset(self, payload: PasswordResetConfirm) -> None:
        now = datetime.now(UTC)
        token_hash = hash_password_reset_token(payload.token, secret_key=self.settings.jwt_secret_key)
        tokens = PasswordResetTokenRepository(self.session)
        reset_token = await tokens.get_by_token_hash(token_hash)

        if (
            reset_token is None
            or reset_token.used_at is not None
            or reset_token.expires_at <= now
        ):
            raise InvalidPasswordResetTokenError

        users = UserRepository(self.session)
        user = await users.get(reset_token.user_id)
        if user is None:
            raise InvalidPasswordResetTokenError

        user.password_hash = generate_password_hash(
            payload.password,
            iterations=self.settings.password_hash_iterations,
        )
        await tokens.mark_active_tokens_used_for_user(user.id, used_at=now)
        await self.session.commit()

    def create_user_access_token(self, user: User) -> tuple[str, int]:
        expires_delta = timedelta(minutes=self.settings.access_token_expires_minutes)
        token = create_access_token(
            subject=user.id,
            secret_key=self.settings.jwt_secret_key,
            expires_delta=expires_delta,
        )
        return token, int(expires_delta.total_seconds())

    async def _try_send_password_reset_email(self, *, user: User, reset_url: str) -> bool:
        if user.workspace_id is None:
            return False

        connection = await GmailConnectionRepository(self.session).get_by_workspace(
            user.workspace_id
        )
        if connection is None or connection.sync_status != GmailConnectionStatus.CONNECTED.value:
            return False

        try:
            access_token = await GmailSyncService(
                session=self.session,
                settings=self.settings,
            )._get_valid_access_token(connection)
            message = EmailMessage()
            message["To"] = user.email
            message["From"] = connection.gmail_email
            message["Subject"] = "Reset your Gmail Support Agent password"
            message.set_content(
                "\n".join(
                    [
                        f"Hi {user.name},",
                        "",
                        "We received a request to reset your Gmail Support Agent password.",
                        f"Use this one-time link within {self.settings.password_reset_expires_minutes} minutes:",
                        "",
                        reset_url,
                        "",
                        "If you did not request this, you can ignore this email.",
                    ]
                )
            )
            raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode("ascii")
            async with httpx.AsyncClient(timeout=20) as client:
                response = await client.post(
                    GMAIL_SEND_URL,
                    headers={"Authorization": f"Bearer {access_token}"},
                    json={"raw": raw_message},
                )
            return response.status_code < 400
        except (GmailTokenRefreshError, httpx.HTTPError, ValueError):
            return False

    def _should_return_debug_reset_link(self) -> bool:
        return self.settings.password_reset_debug_links_enabled or self.settings.app_env in {
            "local",
            "development",
            "test",
        }


def build_password_reset_url(settings: Settings, *, token: str) -> str:
    return f"{settings.web_app_url.rstrip('/')}/reset-password?{urlencode({'token': token})}"
