"""JWT access-token creation and validation."""

from datetime import datetime, timedelta, timezone

import jwt


ALGORITHM = "HS256"
TOKEN_ISSUER = "hardware-catalog"
TOKEN_AUDIENCE = "hardware-catalog-api"
ACCESS_TOKEN_MINUTES = 15
MAX_USER_ID = 2147483647


def _validate_secret_key(secret_key: str) -> None:
    if not isinstance(secret_key, str):
        raise ValueError("Invalid JWT signing configuration.")

    try:
        key_bytes = secret_key.encode("utf-8")
    except UnicodeEncodeError:
        raise ValueError("Invalid JWT signing configuration.") from None

    if not secret_key.strip() or len(key_bytes) < 32:
        raise ValueError("Invalid JWT signing configuration.")


def create_access_token(user_id: int, secret_key: str) -> str:
    _validate_secret_key(secret_key)

    if type(user_id) is not int or not 1 <= user_id <= MAX_USER_ID:
        raise ValueError("User ID must be a positive PostgreSQL integer.")

    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + timedelta(minutes=ACCESS_TOKEN_MINUTES),
        "iss": TOKEN_ISSUER,
        "aud": TOKEN_AUDIENCE,
    }

    return jwt.encode(payload, secret_key, algorithm=ALGORITHM)


def get_user_id_from_token(token: str, secret_key: str) -> int:
    _validate_secret_key(secret_key)

    if not isinstance(token, str) or not token:
        raise jwt.InvalidTokenError("Invalid access token.")

    try:
        payload = jwt.decode(
            token,
            secret_key,
            algorithms=[ALGORITHM],
            issuer=TOKEN_ISSUER,
            audience=TOKEN_AUDIENCE,
            options={
                "require": ["sub", "iat", "exp", "iss", "aud"],
                "strict_aud": True,
            },
        )
    except (jwt.InvalidTokenError, UnicodeError):
        raise jwt.InvalidTokenError("Invalid access token.") from None

    subject = payload["sub"]
    if not (
        isinstance(subject, str)
        and 1 <= len(subject) <= 10
        and subject.isascii()
        and subject.isdecimal()
    ):
        raise jwt.InvalidTokenError("Invalid access token.")

    user_id = int(subject)
    if not 1 <= user_id <= MAX_USER_ID or str(user_id) != subject:
        raise jwt.InvalidTokenError("Invalid access token.")

    if type(payload["iat"]) is not int or type(payload["exp"]) is not int:
        raise jwt.InvalidTokenError("Invalid access token.")

    return user_id