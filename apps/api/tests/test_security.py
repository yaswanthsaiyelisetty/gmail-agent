from datetime import timedelta
from uuid import uuid4

import pytest

from app.core.security import (
    TokenError,
    create_access_token,
    decode_access_token,
    generate_password_hash,
    generate_password_reset_token,
    hash_password_reset_token,
    verify_password,
)


def test_password_hash_roundtrip() -> None:
    password_hash = generate_password_hash("correct horse battery staple", iterations=100_000)

    assert password_hash.startswith("pbkdf2_sha256$")
    assert verify_password("correct horse battery staple", password_hash)
    assert not verify_password("wrong-password", password_hash)


def test_access_token_roundtrip() -> None:
    subject = uuid4()

    token = create_access_token(
        subject=subject,
        secret_key="unit-test-secret",
        expires_delta=timedelta(minutes=15),
    )
    payload = decode_access_token(token, secret_key="unit-test-secret")

    assert payload["sub"] == str(subject)
    assert payload["type"] == "access"


def test_access_token_rejects_wrong_secret() -> None:
    token = create_access_token(
        subject=uuid4(),
        secret_key="unit-test-secret",
        expires_delta=timedelta(minutes=15),
    )

    with pytest.raises(TokenError):
        decode_access_token(token, secret_key="different-secret")


def test_access_token_rejects_expired_token() -> None:
    token = create_access_token(
        subject=uuid4(),
        secret_key="unit-test-secret",
        expires_delta=timedelta(seconds=-1),
    )

    with pytest.raises(TokenError):
        decode_access_token(token, secret_key="unit-test-secret")


def test_password_reset_token_hash_is_secret_bound() -> None:
    token = generate_password_reset_token()

    assert len(token) >= 32
    assert hash_password_reset_token(token, secret_key="one") != hash_password_reset_token(
        token,
        secret_key="two",
    )
