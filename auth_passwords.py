"""Password hashing and verification for user accounts."""

from secrets import token_urlsafe

from pwdlib import PasswordHash
from pwdlib.exceptions import HashVerificationError, UnknownHashError


_password_hasher = PasswordHash.recommended()
_DUMMY_PASSWORD_HASH = _password_hasher.hash(token_urlsafe(32))


def hash_password(password: str) -> str:
    return _password_hasher.hash(password)


def verify_password(password: str, stored_hash: str | None) -> bool:
    comparison_hash = (
        stored_hash if stored_hash is not None else _DUMMY_PASSWORD_HASH
    )

    try:
        matches = _password_hasher.verify(password, comparison_hash)
    except (UnknownHashError, HashVerificationError):
        _password_hasher.verify(password, _DUMMY_PASSWORD_HASH)
        return False

    return stored_hash is not None and matches