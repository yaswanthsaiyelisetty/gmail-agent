from dataclasses import dataclass
from datetime import timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.security import create_access_token, generate_password_hash, verify_password
from app.models.user import User, UserRole
from app.repositories.users import UserRepository
from app.schemas.auth import UserCreate


class EmailAlreadyRegisteredError(Exception):
    """Raised when a signup email already belongs to a user."""


class InvalidCredentialsError(Exception):
    """Raised when login credentials are invalid."""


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

    def create_user_access_token(self, user: User) -> tuple[str, int]:
        expires_delta = timedelta(minutes=self.settings.access_token_expires_minutes)
        token = create_access_token(
            subject=user.id,
            secret_key=self.settings.jwt_secret_key,
            expires_delta=expires_delta,
        )
        return token, int(expires_delta.total_seconds())
