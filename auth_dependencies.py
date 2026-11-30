"""Authentication and administrator-access dependencies for API routes."""

from typing import Annotated

from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
import jwt

from auth_config import get_jwt_secret_key
from auth_models import UserPublic
from auth_service import get_user_by_id
from auth_tokens import get_user_id_from_token


oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="auth/login",
    auto_error=False,
)


def get_current_user(
    token: Annotated[str | None, Depends(oauth2_scheme)],
) -> UserPublic:
    credentials_error = HTTPException(
        status_code=401,
        detail="Could not validate credentials",
        headers={
            "WWW-Authenticate": "Bearer",
            "Cache-Control": "no-store",
        },
    )

    if not token:
        raise credentials_error

    secret_key = get_jwt_secret_key()
    try:
        user_id = get_user_id_from_token(token, secret_key)
    except jwt.InvalidTokenError:
        raise credentials_error from None

    user = get_user_by_id(user_id)
    if user is None or not user.is_active:
        raise credentials_error

    return UserPublic.model_validate(user.model_dump())


def require_admin(
    current_user: Annotated[UserPublic, Depends(get_current_user)],
) -> UserPublic:
    if not current_user.is_admin:
        raise HTTPException(
            status_code=403,
            detail="Administrator access required",
            headers={"Cache-Control": "no-store"},
        )

    return current_user