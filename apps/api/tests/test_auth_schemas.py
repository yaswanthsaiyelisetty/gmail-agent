import pytest
from pydantic import ValidationError

from app.schemas.auth import PasswordResetConfirm, PasswordResetRequest, UserCreate, UserLogin


def test_user_create_normalizes_email() -> None:
    payload = UserCreate(
        name="Admin User",
        email=" ADMIN@Example.COM ",
        password="safe-password",
    )

    assert payload.email == "admin@example.com"


def test_user_login_rejects_invalid_email() -> None:
    with pytest.raises(ValidationError):
        UserLogin(email="not-an-email", password="safe-password")


def test_password_reset_request_normalizes_email() -> None:
    payload = PasswordResetRequest(email=" SUPPORT@Example.COM ")

    assert payload.email == "support@example.com"


def test_password_reset_confirm_requires_secure_password() -> None:
    with pytest.raises(ValidationError):
        PasswordResetConfirm(token="a" * 40, password="short")
