from urllib.parse import parse_qs, urlparse
from uuid import uuid4

import pytest

from app.core.config import Settings
from app.core.encryption import TokenCipher
from app.models.user import User, UserRole
from app.services.gmail import (
    GOOGLE_AUTHORIZATION_URL,
    GmailOAuthService,
    InvalidOAuthStateError,
    create_oauth_state,
    decode_oauth_state,
)


def test_token_cipher_roundtrip() -> None:
    cipher = TokenCipher("test-token-encryption-secret")

    encrypted_value = cipher.encrypt("gmail-refresh-token")

    assert encrypted_value != "gmail-refresh-token"
    assert cipher.decrypt(encrypted_value) == "gmail-refresh-token"


def test_oauth_state_roundtrip() -> None:
    user_id = uuid4()
    workspace_id = uuid4()

    state = create_oauth_state(
        user_id=user_id,
        workspace_id=workspace_id,
        secret_key="state-secret",
    )
    decoded = decode_oauth_state(state, secret_key="state-secret")

    assert decoded.user_id == user_id
    assert decoded.workspace_id == workspace_id


def test_oauth_state_rejects_tampering() -> None:
    state = create_oauth_state(user_id=uuid4(), workspace_id=uuid4(), secret_key="state-secret")

    with pytest.raises(InvalidOAuthStateError):
        decode_oauth_state(f"{state}tampered", secret_key="state-secret")


def test_build_authorization_url_uses_offline_gmail_scopes() -> None:
    workspace_id = uuid4()
    user = User(
        id=uuid4(),
        name="Admin",
        email="admin@example.com",
        password_hash="unused",
        role=UserRole.ADMIN,
        workspace_id=workspace_id,
    )
    settings = Settings(
        google_oauth_client_id="client-id",
        google_oauth_client_secret="client-secret",
        google_oauth_redirect_uri="http://localhost:8000/api/v1/gmail/callback",
        jwt_secret_key="state-secret",
    )
    response = GmailOAuthService(session=None, settings=settings).build_authorization_url(user)  # type: ignore[arg-type]
    parsed = urlparse(response.authorization_url)
    query = parse_qs(parsed.query)

    assert f"{parsed.scheme}://{parsed.netloc}{parsed.path}" == GOOGLE_AUTHORIZATION_URL
    assert query["client_id"] == ["client-id"]
    assert query["access_type"] == ["offline"]
    assert query["prompt"] == ["consent"]
    assert "https://www.googleapis.com/auth/gmail.readonly" in query["scope"][0]
    assert "https://www.googleapis.com/auth/gmail.send" in query["scope"][0]
    decoded_state = decode_oauth_state(query["state"][0], secret_key="state-secret")
    assert decoded_state.workspace_id == workspace_id
