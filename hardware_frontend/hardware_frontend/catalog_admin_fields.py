"""Reusable input fields for the catalog management forms."""

import reflex as rx

from .catalog_admin_state import CatalogAdminState
from .catalog_styles import CATALOG_CONTROL_STYLE


def catalog_admin_field(
    state: type[CatalogAdminState],
    label: str,
    name: str,
    *,
    field_id: str | None = None,
    input_type: str = "text",
    required: bool = True,
    max_length: int | None = None,
    minimum: str | None = None,
    maximum: str | None = None,
    step: str | None = None,
) -> rx.Component:
    input_id = field_id or f"{state.RESOURCE}-admin-{name}"
    return rx.vstack(
        rx.el.label(
            label,
            html_for=input_id,
            font_size="0.875rem",
            font_weight="500",
        ),
        rx.input(
            id=input_id,
            name=name,
            type=input_type,
            value=getattr(state, f"{name}_input"),
            on_change=lambda new_value: state.set_input(name, new_value),
            debounce_timeout=0,
            required=required,
            min_length=1 if required and input_type == "text" else None,
            max_length=max_length,
            min=minimum,
            max=maximum,
            step=step,
            disabled=state.is_loading,
            width="100%",
            size="3",
            style=CATALOG_CONTROL_STYLE,
        ),
        spacing="2",
        align="start",
        width="100%",
        min_width="0",
    )