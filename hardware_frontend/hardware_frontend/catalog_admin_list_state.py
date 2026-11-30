"""Shared per-item list editing for catalog management states."""

import json
from typing import Any, ClassVar

import reflex as rx
from pydantic import BaseModel

from .catalog_admin_state import CatalogAdminState


class CatalogListAdminState(CatalogAdminState, mixin=True):
    LIST_FIELDS: ClassVar[tuple[str, ...]] = ()

    def _set_item(self, item: BaseModel):
        super()._set_item(item)
        for field in type(self).LIST_FIELDS:
            setattr(
                self, f"{field}_input",
                json.dumps(getattr(item, field), ensure_ascii=False),
            )

    def _read_list_items(self, field: str) -> list[str] | None:
        if not isinstance(field, str) or field not in type(self).LIST_FIELDS:
            return None
        raw = getattr(self, f"{field}_input")
        if raw == "":
            return []
        if not isinstance(raw, str):
            return None
        try:
            values = json.loads(raw)
        except (ValueError, RecursionError):
            return None
        if not isinstance(values, list) or any(not isinstance(value, str) for value in values):
            return None
        return values

    def _list_items(self, field: str) -> list[str]:
        values = self._read_list_items(field)
        return values if values is not None else []

    @rx.event
    def add_list_item(self, field: str):
        if self.is_loading:
            return
        values = self._read_list_items(field)
        if values is None:
            return
        values.append("")
        setattr(self, f"{field}_input", json.dumps(values, ensure_ascii=False))

    @rx.event
    def set_list_item(self, field: str, index: int, value: str):
        if self.is_loading or type(index) is not int or not isinstance(value, str):
            return
        values = self._read_list_items(field)
        if values is None or not 0 <= index < len(values):
            return
        values[index] = value
        setattr(self, f"{field}_input", json.dumps(values, ensure_ascii=False))

    @rx.event
    def remove_list_item(self, field: str, index: int):
        if self.is_loading or type(index) is not int:
            return
        values = self._read_list_items(field)
        if values is None or not 0 <= index < len(values):
            return
        values.pop(index)
        setattr(self, f"{field}_input", json.dumps(values, ensure_ascii=False))

    @rx.event
    async def save_item(self, form_data: dict[str, Any]):
        if isinstance(form_data, dict):
            form_data = {
                **form_data,
                **{
                    field: getattr(self, f"{field}_input")
                    for field in type(self).LIST_FIELDS
                },
            }
        async for event in CatalogAdminState.save_item(self, form_data):
            yield event