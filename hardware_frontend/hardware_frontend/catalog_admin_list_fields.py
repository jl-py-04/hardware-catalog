"""Reusable list editing fields for catalog management forms."""

import reflex as rx

from .catalog_admin_list_state import CatalogListAdminState
from .catalog_styles import (
    CATALOG_CONTROL_STYLE,
    CATALOG_PRIMARY_BUTTON_STYLE,
    CATALOG_SECONDARY_BUTTON_STYLE,
)


def catalog_admin_list_field(
    state: type[CatalogListAdminState],
    label: str,
    field: str,
    items: rx.Var[list[str]],
    *,
    item_label: str = "form factor",
    max_length: int = 30,
) -> rx.Component:
    if field not in state.LIST_FIELDS:
        raise ValueError("Unknown catalog list field.")
    input_id = f"{state.RESOURCE}-admin-{field}"

    def list_item(value: rx.Var[str], index: rx.Var[int]) -> rx.Component:
        item_id = input_id + "-item-" + index.to_string()
        return rx.vstack(
            rx.el.label(
                label, " item ", index + 1, html_for=item_id,
                font_size="0.875rem", font_weight="500",
            ),
            rx.flex(
                rx.input(
                    id=item_id,
                    name="draft-" + field + "-" + index.to_string(),
                    value=value,
                    on_change=lambda new_value: state.set_list_item(
                        field, index, new_value,
                    ),
                    debounce_timeout=0,
                    required=True,
                    min_length=1,
                    max_length=max_length,
                    disabled=state.is_loading,
                    width="100%",
                    size="3",
                    style=CATALOG_CONTROL_STYLE,
                    flex="1",
                    min_width="0",
                ),
                rx.button(
                    "Remove",
                    on_click=state.remove_list_item(field, index),
                    type="button",
                    disabled=state.is_loading,
                    variant="soft",
                    color_scheme="red",
                    size="3",
                    flex_shrink="0",
                    style={
                        **CATALOG_PRIMARY_BUTTON_STYLE,
                        "background": "#8f232c",
                        "border": "1px solid #b43b47",
                        "&:not(:disabled):hover": {"background": "#a62b37"},
                    },
                ),
                direction={"initial": "column", "sm": "row"},
                align="stretch",
                gap="0.5rem",
                width="100%",
                min_width="0",
            ),
            spacing="2", align="start", width="100%", min_width="0",
        )

    return rx.el.fieldset(
        rx.el.legend(
            label,
            font_size="0.875rem",
            font_weight="500",
            margin_bottom="0.5rem",
        ),
        rx.vstack(
            rx.el.input(
                id=input_id + "-data",
                name=field,
                type="hidden",
                value=getattr(state, f"{field}_input"),
                read_only=True,
            ),
            rx.foreach(items, list_item),
            rx.text(f"Add at least one {item_label}.", size="2", color="gray"),
            rx.button(
                f"Add {item_label}",
                on_click=state.add_list_item(field),
                type="button",
                disabled=state.is_loading,
                variant="soft",
                size="3",
                style=CATALOG_SECONDARY_BUTTON_STYLE,
            ),
            spacing="3", align="start", width="100%", min_width="0",
        ),
        width="100%",
        min_width="0",
        margin="0",
        padding="0",
        border="0",
    )