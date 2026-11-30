"""Small HTTP helpers for the backend authentication endpoints."""

from typing import Literal, TypeVar

import httpx
from pydantic import BaseModel, ConfigDict, Field, SecretStr, ValidationError


API_URL = "http://127.0.0.1:8000"
AUTH_RATE_LIMIT_MESSAGE = "Too many attempts. Please wait a moment and try again."
AUTH_SERVICE_UNAVAILABLE_MESSAGE = "Authentication service is unavailable. Please try again later."
ResponseModel = TypeVar("ResponseModel", bound=BaseModel)


class AuthAPIError(Exception):
    def __init__(self, message: str, status_code: int | None = None):
        self.message = message
        self.status_code = status_code
        super().__init__(message)


class AuthUserData(BaseModel):
    model_config = ConfigDict(
        strict=True, extra="forbid", hide_input_in_errors=True,
    )

    id: int = Field(gt=0)
    username: str = Field(min_length=1)
    is_active: bool
    is_admin: bool
    created_at: str = Field(min_length=1)


class AuthTokenData(BaseModel):
    model_config = ConfigDict(
        strict=True, extra="forbid", hide_input_in_errors=True,
    )

    access_token: SecretStr = Field(min_length=1, exclude=True, repr=False)
    token_type: Literal["bearer"]


def _send_request(
    method: str,
    path: str,
    *,
    json_body: dict[str, str] | None = None,
    form_data: dict[str, str] | None = None,
    access_token: SecretStr | None = None,
) -> httpx.Response:
    headers = {"Accept": "application/json"}
    if access_token is not None:
        headers["Authorization"] = f"Bearer {access_token.get_secret_value()}"

    try:
        with httpx.Client(
            timeout=10.0,
            follow_redirects=False,
            trust_env=False,
        ) as client:
            response = client.request(
                method,
                f"{API_URL}{path}",
                headers=headers,
                json=json_body,
                data=form_data,
            )
    except httpx.HTTPError:
            raise AuthAPIError(AUTH_SERVICE_UNAVAILABLE_MESSAGE) from None

    return response


def _request(
    method: str,
    path: str,
    expected_status: int,
    response_model: type[ResponseModel],
    *,
    json_body: dict[str, str] | None = None,
    form_data: dict[str, str] | None = None,
    access_token: SecretStr | None = None,
) -> ResponseModel:
    response = _send_request(
        method, path, json_body=json_body, form_data=form_data,
        access_token=access_token,
    )

    status_code = response.status_code
    if status_code != expected_status:
        messages = {
            401: "Authentication failed.",
            409: "This username is already taken.",
            422: "Please check your username and password.",
            429: AUTH_RATE_LIMIT_MESSAGE,
            503: AUTH_SERVICE_UNAVAILABLE_MESSAGE,
        }
        raise AuthAPIError(
            messages.get(status_code, "Authentication request failed."),
            status_code,
        )

    try:
        payload = response.json()
        if not isinstance(payload, dict):
            raise ValueError
        return response_model.model_validate(payload)
    except (ValueError, ValidationError):
        raise AuthAPIError(
            "Invalid authentication response.", status_code,
        ) from None


def register_user(username: str, password: str) -> AuthUserData:
    return _request(
        "POST", "/auth/register", 201, AuthUserData,
        json_body={"username": username, "password": password},
    )


def login_user(username: str, password: str) -> AuthTokenData:
    return _request(
        "POST", "/auth/login", 200, AuthTokenData,
        form_data={"username": username, "password": password},
    )


def get_current_user(access_token: SecretStr) -> AuthUserData:
    return _request(
        "GET", "/auth/me", 200, AuthUserData,
        access_token=access_token,
    )


def delete_current_account(
    access_token: SecretStr,
    current_password: SecretStr,
    confirmation: str,
) -> None:
    response = _send_request(
        "DELETE", "/auth/me",
        json_body={
            "current_password": current_password.get_secret_value(),
            "confirmation": confirmation,
        },
        access_token=access_token,
    )
    status_code = response.status_code
    if status_code == 204:
        return None

    messages = {
        400: "Current password is incorrect.",
        401: "Authentication failed.",
        403: "Account deletion is not allowed for this account.",
        422: "Please check your current password and type DELETE to confirm.",
        429: AUTH_RATE_LIMIT_MESSAGE,
        503: AUTH_SERVICE_UNAVAILABLE_MESSAGE,
    }
    raise AuthAPIError(
        messages.get(status_code, "Account deletion failed."), status_code,
    )