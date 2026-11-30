"""Bounded HTTP endpoints for registration, login, and account management."""

import asyncio
import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.routing import APIRoute
from fastapi.security import OAuth2PasswordRequestForm
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.requests import ClientDisconnect

from auth_config import get_jwt_secret_key
from auth_dependencies import get_current_user
from auth_limits import AuthLimitError, AuthRequestLimiter
from auth_models import Token, UserCreate, UserDeleteRequest, UserPublic
from auth_service import (
    AccountDeletionNotAllowedError,
    InvalidCurrentPasswordError,
    UsernameAlreadyExistsError,
    authenticate_user,
    create_user,
    delete_own_account,
)
from auth_tokens import create_access_token


MAX_AUTH_BODY_BYTES = 16384
AUTH_BODY_SECONDS = 5
auth_limiter = AuthRequestLimiter()
logger = logging.getLogger(__name__)
AUTH_WRITE_RESPONSES = {
    400: {"description": "Invalid or interrupted authentication request."},
    408: {"description": "Authentication request body timed out."},
    413: {"description": "Authentication request exceeds 16 KiB."},
    415: {"description": "Unsupported authentication request format or encoding."},
    429: {"description": "Temporary authentication limit; follow Retry-After."},
    503: {"description": "Authentication service is temporarily unavailable."},
}


def _rate_limit_error(error: AuthLimitError) -> HTTPException:
    return HTTPException(
        status_code=429,
        detail="Too many authentication attempts. Please try again later.",
        headers={"Retry-After": str(error.retry_after)},
    )


def _start_password_work() -> None:
    try:
        auth_limiter.acquire_work()
    except AuthLimitError as error:
        raise _rate_limit_error(error) from None


async def _read_auth_body(request: Request, operation: str) -> None:
    encoding = request.headers.get("content-encoding", "").strip().lower()
    if encoding not in {"", "identity"}:
        raise HTTPException(status_code=415, detail="Unsupported authentication request encoding.")
    media_type = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
    allowed = {"application/x-www-form-urlencoded", "multipart/form-data"} if operation == "login" else {"application/json"}
    if media_type not in allowed:
        raise HTTPException(status_code=415, detail="Unsupported authentication request format.")

    declared_length = request.headers.get("content-length")
    if declared_length is not None:
        text = declared_length.strip()
        if not text or not text.isascii() or not text.isdecimal():
            raise HTTPException(status_code=400, detail="Invalid authentication request length.")
        text = text.lstrip("0") or "0"
        if len(text) > 5 or int(text) > MAX_AUTH_BODY_BYTES:
            raise HTTPException(status_code=413, detail="Authentication request is too large.")

    body = bytearray()
    try:
        async with asyncio.timeout(AUTH_BODY_SECONDS):
            async for chunk in request.stream():
                if len(body) + len(chunk) > MAX_AUTH_BODY_BYTES:
                    raise HTTPException(status_code=413, detail="Authentication request is too large.")
                body.extend(chunk)
    except TimeoutError:
        raise HTTPException(status_code=408, detail="Authentication request timed out.") from None
    except ClientDisconnect:
        raise HTTPException(status_code=400, detail="Authentication request was interrupted.") from None
    # Starlette reuses this bounded body for both JSON and form parsing.
    request._body = bytes(body)


def _safe_validation_errors(error: RequestValidationError) -> list[dict]:
    safe_errors = []

    for issue in error.errors():
        location = issue.get("loc", ())

        if location == ("body", "username"):
            safe_location = ["body", "username"]
            message = "Invalid username."
        elif location == ("body", "password"):
            safe_location = ["body", "password"]
            message = "Invalid password."
        elif location == ("body", "current_password"):
            safe_location = ["body", "current_password"]
            message = "Invalid current password."
        elif location == ("body", "confirmation"):
            safe_location = ["body", "confirmation"]
            message = "Type DELETE to confirm."
        else:
            safe_location = ["body"]
            message = "Invalid authentication request."

        safe_errors.append(
            {
                "loc": safe_location,
                "msg": message,
                "type": "value_error",
            }
        )

    return safe_errors


class AuthRoute(APIRoute):
    def get_route_handler(self):
        original_route_handler = super().get_route_handler()

        async def safe_route_handler(request: Request) -> Response:
            try:
                operation = {
                    ("POST", "login"): "login",
                    ("POST", "register"): "register",
                    ("DELETE", "me"): "delete",
                }.get((request.method, self.path.rsplit("/", 1)[-1]))
                if operation is not None:
                    try:
                        auth_limiter.admit_request(operation)
                    except AuthLimitError as error:
                        raise _rate_limit_error(error) from None
                    await _read_auth_body(request, operation)
                response = await original_route_handler(request)
            except RequestValidationError as error:
                raise HTTPException(
                    status_code=422,
                    detail=_safe_validation_errors(error),
                    headers={"Cache-Control": "no-store"},
                ) from None
            except StarletteHTTPException as error:
                error.headers = {
                    **(error.headers or {}),
                    "Cache-Control": "no-store",
                }
                raise
            except Exception as error:
                logger.warning("Authentication endpoint failure type=%s", type(error).__name__)
                raise HTTPException(
                    status_code=503,
                    detail="Authentication service is unavailable.",
                    headers={"Cache-Control": "no-store"},
                ) from None

            response.headers["Cache-Control"] = "no-store"
            return response

        return safe_route_handler


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
    route_class=AuthRoute,
)


@router.post("/register", status_code=201, response_model=UserPublic, responses=AUTH_WRITE_RESPONSES)
def register_user(user_data: UserCreate) -> UserPublic:
    _start_password_work()
    try:
        return create_user(user_data)
    except UsernameAlreadyExistsError:
        raise HTTPException(
            status_code=409,
            detail="Username is already taken",
        ) from None
    finally:
        auth_limiter.release_work()


@router.post("/login", response_model=Token, responses=AUTH_WRITE_RESPONSES)
def login_user(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
) -> Token:
    credentials_error = HTTPException(
        status_code=401,
        detail="Incorrect username or password",
        headers={"WWW-Authenticate": "Bearer"},
    )

    username = form_data.username.strip().lower()
    password = form_data.password

    if not username or len(username) > 30 or not 1 <= len(password) <= 128:
        raise credentials_error
    try:
        auth_limiter.admit_login_name(username)
    except ValueError:
        raise credentials_error from None
    except AuthLimitError as error:
        raise _rate_limit_error(error) from None

    _start_password_work()
    try:
        secret_key = get_jwt_secret_key()
        user = authenticate_user(username, password)
        if user is None:
            raise credentials_error

        access_token = create_access_token(user.id, secret_key)
        return Token(access_token=access_token)
    finally:
        auth_limiter.release_work()


@router.get("/me", response_model=UserPublic)
def read_current_user(
    current_user: Annotated[UserPublic, Depends(get_current_user)],
) -> UserPublic:
    return current_user


@router.delete("/me", status_code=204, response_class=Response, responses=AUTH_WRITE_RESPONSES)
def delete_current_account(
    deletion_data: UserDeleteRequest,
    current_user: Annotated[UserPublic, Depends(get_current_user)],
) -> Response:
    _start_password_work()
    try:
        delete_own_account(
            current_user.id, deletion_data.current_password.get_secret_value(),
        )
    except InvalidCurrentPasswordError:
        raise HTTPException(
            status_code=400,
            detail="Current password is incorrect",
        ) from None
    except AccountDeletionNotAllowedError:
        raise HTTPException(
            status_code=403,
            detail="Account deletion is not allowed for this account",
        ) from None
    finally:
        auth_limiter.release_work()

    return Response(status_code=204)