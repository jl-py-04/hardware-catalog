"""Shared session behavior for the catalog management interfaces."""

import asyncio
from typing import Any, ClassVar

import reflex as rx
from pydantic import BaseModel, ValidationError
from reflex_base.event import EventHandler

from .auth_state import AuthState
from .catalog_admin_models import CatalogStockUpdate
from .catalog_client import CatalogAPIError, CatalogMethod, catalog_request


def _read_item_id(
    form_data: dict[str, Any], item_label: str, field: str = "item_id",
) -> int:
    value = form_data.get(field) if isinstance(form_data, dict) else None
    if isinstance(value, str):
        try:
            value = int(value.strip())
        except ValueError:
            raise CatalogAPIError(f"Enter a valid {item_label} ID.") from None
    if type(value) is not int or not 1 <= value <= 2147483647:
        raise CatalogAPIError(f"Enter a valid {item_label} ID.")
    return value


def _form_values(
    form_data: dict[str, Any], model: type[BaseModel],
) -> dict[str, Any]:
    if not isinstance(form_data, dict):
        return {}
    return {name: form_data[name] for name in model.model_fields if name in form_data}


class CatalogAdminState(rx.State, mixin=True):
    RESOURCE: ClassVar[str]
    DEFAULT_CATEGORY: ClassVar[str]
    ITEM_LABEL: ClassVar[str]
    WRITE_MODEL: ClassVar[type[BaseModel]]
    RESPONSE_MODEL: ClassVar[type[BaseModel]]
    REFRESH_EVENT: ClassVar[EventHandler]

    category_input: str = ""
    manufacturer_input: str = ""
    model_input: str = ""
    price_input: str = ""
    stock_input: str = ""
    is_loading: bool = False
    error_message: str = ""
    success_message: str = ""

    _selected_id: int | None = None

    @rx.var
    def selected_id(self) -> int:
        return self._selected_id if self._selected_id is not None else 0

    @rx.var
    def is_editing(self) -> bool:
        return self._selected_id is not None

    def _reset_form(self):
        self._selected_id = None
        for name in type(self).WRITE_MODEL.model_fields:
            value = type(self).DEFAULT_CATEGORY if name == "category" else ""
            setattr(self, f"{name}_input", value)

    def _set_item(self, item: BaseModel):
        self._selected_id = getattr(item, "id")
        for name in type(self).WRITE_MODEL.model_fields:
            value = getattr(item, name)
            if value is None:
                text = ""
            elif name == "price":
                text = f"{value:.2f}"
            else:
                text = str(value)
            setattr(self, f"{name}_input", text)

    def _start_action(self):
        self.error_message = ""
        self.success_message = ""
        self.is_loading = True

    def _require_selected_id(self) -> int:
        if self._selected_id is None:
            raise CatalogAPIError(f"Load a {type(self).ITEM_LABEL} first.")
        return self._selected_id

    async def _request(
        self,
        method: CatalogMethod,
        *,
        item_id: int | None = None,
        data: dict[str, Any] | None = None,
    ) -> BaseModel:
        auth = await self.get_state(AuthState)
        if not auth.is_authenticated:
            raise CatalogAPIError("Please log in again.", 401)
        if not auth.is_admin:
            raise CatalogAPIError("Administrator access is required.", 403)
        return await asyncio.to_thread(
            catalog_request, method, type(self).RESOURCE,
            auth._access_token, type(self).RESPONSE_MODEL,
            item_id=item_id, data=data,
        )

    async def _handle_error(self, error: CatalogAPIError):
        if error.status_code == 401:
            auth = await self.get_state(AuthState)
            auth._clear_session()
            self._reset_form()
        self.error_message = error.message

    @rx.event
    def set_input(self, field: str, value: str):
        if self.is_loading or not isinstance(field, str) or not isinstance(value, str):
            return
        if field not in type(self).WRITE_MODEL.model_fields:
            return
        setattr(self, f"{field}_input", value)

    @rx.event
    def new_item(self):
        if self.is_loading:
            return
        self._reset_form()
        self.error_message = ""
        self.success_message = ""

    @rx.event
    async def load_item(self, form_data: dict[str, Any]):
        if self.is_loading:
            return
        self._start_action()
        self._reset_form()
        yield
        try:
            item_id = _read_item_id(form_data, type(self).ITEM_LABEL)
            item = await self._request("GET", item_id=item_id)
            self._set_item(item)
            self.success_message = f"{type(self).ITEM_LABEL} loaded."
        except CatalogAPIError as error:
            await self._handle_error(error)
        finally:
            self.is_loading = False

    @rx.event
    async def save_item(self, form_data: dict[str, Any]):
        if self.is_loading:
            return
        self._start_action()
        yield
        try:
            model = type(self).WRITE_MODEL
            data = model.model_validate(_form_values(form_data, model)).model_dump(mode="json")
            item_id = self._selected_id
            method: CatalogMethod = "POST" if item_id is None else "PUT"
            item = await self._request(method, item_id=item_id, data=data)
            self._set_item(item)
            action = "created" if method == "POST" else "updated"
            self.success_message = f"{type(self).ITEM_LABEL} {action}."
        except ValidationError:
            self.error_message = f"Please check the {type(self).ITEM_LABEL} fields."
        except CatalogAPIError as error:
            await self._handle_error(error)
        finally:
            self.is_loading = False
        if self.success_message:
            yield type(self).REFRESH_EVENT

    @rx.event
    async def update_stock(self, form_data: dict[str, Any]):
        if self.is_loading:
            return
        self._start_action()
        yield
        try:
            item_id = self._require_selected_id()
            data = CatalogStockUpdate.model_validate(
                _form_values(form_data, CatalogStockUpdate)
            ).model_dump(mode="json")
            item = await self._request("PATCH", item_id=item_id, data=data)
            stock = getattr(item, "stock")
            self.stock_input = "" if stock is None else str(stock)
            self.success_message = f"{type(self).ITEM_LABEL} stock updated."
        except ValidationError:
            self.error_message = "Please enter a valid stock value."
        except CatalogAPIError as error:
            await self._handle_error(error)
        finally:
            self.is_loading = False
        if self.success_message:
            yield type(self).REFRESH_EVENT

    @rx.event
    async def delete_item(self, form_data: dict[str, Any]):
        if self.is_loading:
            return
        self._start_action()
        yield
        try:
            item_id = self._require_selected_id()
            if _read_item_id(form_data, type(self).ITEM_LABEL, "confirm_id") != item_id:
                raise CatalogAPIError(
                    f"Enter the selected {type(self).ITEM_LABEL} ID to confirm deletion."
                )
            await self._request("DELETE", item_id=item_id)
            self._reset_form()
            self.success_message = f"{type(self).ITEM_LABEL} deleted."
        except CatalogAPIError as error:
            await self._handle_error(error)
        finally:
            self.is_loading = False
        if self.success_message:
            yield type(self).REFRESH_EVENT