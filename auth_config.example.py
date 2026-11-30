"""JWT signing-key configuration for a new local installation."""

from os import getenv


def get_jwt_secret_key() -> str:
    """Read a private signing key without providing a shared default."""
    secret_key = getenv("JWT_SECRET_KEY", "")
    if not isinstance(secret_key, str) or not secret_key.strip():
        raise RuntimeError("JWT signing configuration is missing or invalid.")

    try:
        key_bytes = secret_key.encode("utf-8")
    except UnicodeEncodeError:
        raise RuntimeError("JWT signing configuration is missing or invalid.") from None
    if len(key_bytes) < 32:
        raise RuntimeError("JWT signing configuration is missing or invalid.")

    return secret_key