from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
from datetime import UTC, datetime, timedelta
from typing import Any, cast
from uuid import UUID


class TokenError(Exception):
    """Raised when a JWT is missing, malformed, expired, or not trusted."""


def generate_password_hash(password: str, *, iterations: int) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return "$".join(
        [
            "pbkdf2_sha256",
            str(iterations),
            _base64url_encode(salt),
            _base64url_encode(digest),
        ]
    )


def verify_password(password: str, password_hash: str) -> bool:
    try:
        algorithm, raw_iterations, raw_salt, expected_digest = password_hash.split("$", maxsplit=3)
        iterations = int(raw_iterations)
    except ValueError:
        return False

    if algorithm != "pbkdf2_sha256":
        return False

    salt = _base64url_decode(raw_salt)
    actual_digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return hmac.compare_digest(_base64url_encode(actual_digest), expected_digest)


def generate_password_reset_token() -> str:
    return secrets.token_urlsafe(32)


def hash_password_reset_token(token: str, *, secret_key: str) -> str:
    digest = hmac.new(
        secret_key.encode("utf-8"),
        token.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return digest


def create_access_token(
    *,
    subject: UUID,
    secret_key: str,
    expires_delta: timedelta,
) -> str:
    issued_at = datetime.now(UTC)
    payload: dict[str, Any] = {
        "sub": str(subject),
        "type": "access",
        "iat": int(issued_at.timestamp()),
        "exp": int((issued_at + expires_delta).timestamp()),
    }
    return _encode_jwt(payload, secret_key=secret_key)


def decode_access_token(token: str, *, secret_key: str) -> dict[str, Any]:
    try:
        encoded_header, encoded_payload, encoded_signature = token.split(".", maxsplit=2)
        header = cast(dict[str, Any], json.loads(_base64url_decode(encoded_header)))
        payload = cast(dict[str, Any], json.loads(_base64url_decode(encoded_payload)))
    except (ValueError, json.JSONDecodeError) as exc:
        raise TokenError("Invalid token format.") from exc

    if header.get("alg") != "HS256" or header.get("typ") != "JWT":
        raise TokenError("Unsupported token header.")

    signing_input = f"{encoded_header}.{encoded_payload}"
    expected_signature = _sign(signing_input, secret_key=secret_key)
    if not hmac.compare_digest(encoded_signature, expected_signature):
        raise TokenError("Invalid token signature.")

    expires_at = payload.get("exp")
    if not isinstance(expires_at, int) or expires_at <= int(datetime.now(UTC).timestamp()):
        raise TokenError("Token has expired.")

    if payload.get("type") != "access" or not isinstance(payload.get("sub"), str):
        raise TokenError("Invalid token payload.")

    return payload


def _encode_jwt(payload: dict[str, Any], *, secret_key: str) -> str:
    header = {"alg": "HS256", "typ": "JWT"}
    encoded_header = _base64url_encode(_json_bytes(header))
    encoded_payload = _base64url_encode(_json_bytes(payload))
    signing_input = f"{encoded_header}.{encoded_payload}"
    signature = _sign(signing_input, secret_key=secret_key)
    return f"{signing_input}.{signature}"


def _sign(signing_input: str, *, secret_key: str) -> str:
    digest = hmac.new(
        secret_key.encode("utf-8"),
        signing_input.encode("utf-8"),
        hashlib.sha256,
    ).digest()
    return _base64url_encode(digest)


def _json_bytes(value: dict[str, Any]) -> bytes:
    return json.dumps(value, separators=(",", ":"), sort_keys=True).encode("utf-8")


def _base64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _base64url_decode(value: str) -> bytes:
    padding = "=" * (-len(value) % 4)
    return base64.urlsafe_b64decode(f"{value}{padding}")
