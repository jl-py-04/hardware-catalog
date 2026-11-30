"""Session state for registration, login, and logout."""

import asyncio
from typing import Any

import reflex as rx
from pydantic import SecretStr

from .auth_client import (
    AUTH_RATE_LIMIT_MESSAGE,
    AUTH_SERVICE_UNAVAILABLE_MESSAGE,
    AuthAPIError,
    AuthUserData,
    delete_current_account,
    get_current_user,
    login_user,
    register_user,
)


def _read_credentials(form_data: dict[str, Any]) -> tuple[str, str]:
    if not isinstance(form_data, dict):
        raise AuthAPIError("Please enter a username and password.")

    username = form_data.get("username", "")
    password = form_data.get("password", "")
    if (
        not isinstance(username, str)
        or not isinstance(password, str)
        or not username.strip()
        or not password
    ):
        raise AuthAPIError("Please enter a username and password.")

    return username, password


class AuthState(rx.State):
    is_loading: bool = False
    error_message: str = ""
    success_message: str = ""

    _access_token: SecretStr | None = None
    _user: AuthUserData | None = None

    @rx.var
    def is_authenticated(self) -> bool:
        return (
            self._access_token is not None
            and self._user is not None
            and self._user.is_active
        )

    @rx.var
    def user_id(self) -> int:
        return self._user.id if self.is_authenticated else 0

    @rx.var
    def username(self) -> str:
        return self._user.username if self.is_authenticated else ""

    @rx.var
    def is_admin(self) -> bool:
        return self._user.is_admin if self.is_authenticated else False

    def _clear_session(self):
        self._access_token = None
        self._user = None

    def _set_user(self, user: AuthUserData):
        if not user.is_active:
            raise AuthAPIError("This account is inactive.", 401)

        self._user = user

    @rx.event
    async def register(self,form_data: dict[str, Any] ):
        if self.is_loading:
            return

        self.error_message = ""
        self.success_message = ""
        try:
            username, password = _read_credentials(form_data)
        except AuthAPIError as error:
            self.error_message = error.message
            return

        self.is_loading = True
        yield
        try:
            await asyncio.to_thread(register_user, username, password)
            self.success_message = "Account created. You can now log in."
        except AuthAPIError as error:
            self.error_message = error.message
        finally:
            self.is_loading = False

    @rx.event
    async def login(self,form_data: dict[str, Any]):
        if self.is_loading:
            return

        self._clear_session()
        self.error_message = ""
        self.success_message = ""
        try:
            username, password = _read_credentials(form_data)
        except AuthAPIError as error:
            self.error_message = error.message
            return

        self.is_loading = True
        yield
        try:
            token = await asyncio.to_thread(login_user, username, password)
            user = await asyncio.to_thread(get_current_user, token.access_token)
            self._set_user(user)
            self._access_token = token.access_token
            self.success_message = "You are now logged in."
        except AuthAPIError as error:
            self._clear_session()
            self.error_message = error.message
        finally:
            self.is_loading = False

    @rx.event
    async def refresh_user(self):
        if self.is_loading:
            return

        self.error_message = ""
        self.success_message = ""
        if self._access_token is None:
            self._clear_session()
            return

        self.is_loading = True
        yield
        try:
            user = await asyncio.to_thread(get_current_user, self._access_token)
            self._set_user(user)
        except AuthAPIError as error:
            if error.status_code == 401:
                self._clear_session()
                self.error_message = "Your session has expired. Please log in again."
            else:
                self.error_message = error.message
        finally:
            self.is_loading = False

    @rx.event
    def logout(self):
        if self.is_loading:
            return

        self._clear_session()
        self.error_message = ""
        self.success_message = "You are now logged out."


    @rx.var
    def can_delete_account(self) -> bool:
        return (
            self.is_authenticated
            and not self.is_admin
            and self.username != "learning_demo"
        )

    @rx.var
    def account_deletion_block_reason(self) -> str:
        if not self.is_authenticated:
            return ""
        if self.is_admin:
            return "Administrator accounts cannot be deleted here."
        if self.username == "learning_demo":
            return "The shared demo account cannot be deleted."
        return ""

    @rx.event
    async def delete_account(self, form_data: dict[str, Any]):
        if self.is_loading:
            return

        self.error_message = ""
        self.success_message = ""
        if (
            not self.is_authenticated
            or self._access_token is None
            or self._user is None
        ):
            self.error_message = "Please log in to delete your account."
            return
        if not self.can_delete_account:
            self.error_message = self.account_deletion_block_reason
            return

        invalid_fields_message = (
            "Please check your current password and type DELETE to confirm."
        )
        if not isinstance(form_data, dict) or set(form_data) != {
            "current_password", "confirmation"
        }:
            self.error_message = invalid_fields_message
            return
        password = form_data["current_password"]
        confirmation = form_data["confirmation"]
        if (
            not isinstance(password, str)
            or not 1 <= len(password) <= 128
            or not isinstance(confirmation, str)
            or confirmation != "DELETE"
        ):
            self.error_message = invalid_fields_message
            return

        access_token = self._access_token
        current_password = SecretStr(password)
        self.is_loading = True
        yield
        try:
            await asyncio.to_thread(
                delete_current_account, access_token, current_password, confirmation
            )
            self._clear_session()
            self.error_message = ""
            self.success_message = "Your account has been deleted."
        except AuthAPIError as error:
            if error.status_code == 401:
                self._clear_session()
                self.error_message = "Your session has expired. Please log in again."
            else:
                self.error_message = {
                    400: "Current password is incorrect.",
                    403: "Account deletion is not allowed for this account.",
                    422: invalid_fields_message,
                    429: AUTH_RATE_LIMIT_MESSAGE,
                    503: AUTH_SERVICE_UNAVAILABLE_MESSAGE,
                }.get(
                    error.status_code,
                    "Account deletion could not be completed. Please try again.",
                )                
                
        finally:
            self.is_loading = False