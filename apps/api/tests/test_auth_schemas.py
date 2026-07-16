import pytest
from pydantic import ValidationError

from app.schemas.auth import UserCreate, UserLogin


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
