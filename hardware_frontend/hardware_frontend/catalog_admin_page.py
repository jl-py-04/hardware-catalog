"""Shared page layout for managing catalog entries."""

import reflex as rx

from .auth_state import AuthState
from .catalog_admin_fields import catalog_admin_field
from .catalog_admin_models import MAX_INTEGER
from .catalog_admin_state import CatalogAdminState
from .catalog_styles import (
    CATALOG_CARD_STYLE,
    CATALOG_CONTROL_STYLE,
    CATALOG_PRIMARY_BUTTON_STYLE,
    CATALOG_SECONDARY_BUTTON_STYLE,
)


def _catalog_editor(
    state: type[CatalogAdminState], extra_fields: list[rx.Component],
) -> rx.Component:
    label = state.ITEM_LABEL
    prefix = f"{state.RESOURCE}-admin"
    return rx.vstack(
        rx.button(
            f"New {label}", on_click=state.new_item,
            type="button", disabled=state.is_loading, variant="soft",
            size="3",
            style=CATALOG_SECONDARY_BUTTON_STYLE,
        ),
        rx.card(
            rx.form(
                rx.vstack(
                    rx.el.label(
                        f"{label} ID",
                        html_for=f"{prefix}-load-id",
                        font_size="0.875rem",
                        font_weight="500",
                    ),
                    rx.flex(
                        rx.input(
                            id=f"{prefix}-load-id", name="item_id", type="number",
                            min="1", max=str(MAX_INTEGER), step="1", required=True,
                            placeholder=f"Enter a {label} ID",
                            disabled=state.is_loading, width="100%",
                            flex="1", min_width="0",
                            size="3",
                            style=CATALOG_CONTROL_STYLE,
                        ),
                        rx.button(
                            f"Load {label}", type="submit", disabled=state.is_loading,
                            flex_shrink="0",
                            size="3",
                            style=CATALOG_PRIMARY_BUTTON_STYLE,
                        ),
                        direction={"initial": "column", "sm": "row"},
                        gap="0.75rem", width="100%",
                    ),
                    spacing="2", align="start", width="100%",
                ),
                on_submit=state.load_item, reset_on_submit=True, width="100%",
            ),
            size="3", width="100%",
            style={**CATALOG_CARD_STYLE, "height": "auto"},
        ),
        rx.card(
            rx.vstack(
                rx.heading(
                    rx.cond(state.is_editing, f"Edit {label}", f"Create {label}"),
                    size="5", as_="h2",
                ),
                rx.cond(
                    state.is_editing,
                    rx.badge(f"Selected {label} ID: ", state.selected_id),
                ),
                rx.form(
                    rx.vstack(
                        rx.grid(
                            catalog_admin_field(state, "Category", "category", max_length=50),
                            catalog_admin_field(state, "Manufacturer", "manufacturer", max_length=100),
                            catalog_admin_field(state, "Model", "model", max_length=100),
                            catalog_admin_field(
                                state, "Price (EUR)", "price", input_type="number",
                                minimum="0", maximum="99999999.99", step="0.01",
                            ),
                            catalog_admin_field(
                                state, "Stock", "stock", input_type="number",
                                minimum="0", maximum=str(MAX_INTEGER), step="1",
                            ),
                            *extra_fields,
                            columns={"initial": "1", "sm": "2"}, spacing="4", width="100%",
                        ),
                        rx.text(
                            f"Price and stock are required when saving all {label} details. "
                            "Leave optional fields blank to clear them.",
                            size="2", color="gray",
                        ),
                        rx.button(
                            rx.cond(state.is_editing, "Save changes", f"Create {label}"),
                            type="submit", disabled=state.is_loading,
                            size="3",
                            style=CATALOG_PRIMARY_BUTTON_STYLE,
                        ),
                        spacing="4", align="start", width="100%",
                    ),
                    on_submit=state.save_item, reset_on_submit=False, width="100%",
                ),
                spacing="4", align="start", width="100%",
            ),
            size="3", width="100%",
            style={**CATALOG_CARD_STYLE, "height": "auto"},
        ),
        rx.cond(
            state.is_editing,
            rx.vstack(
                rx.card(
                    rx.form(
                        rx.vstack(
                            rx.heading("Update stock only", size="5", as_="h2"),
                            catalog_admin_field(
                                state, "New stock", "stock", field_id=f"{prefix}-stock-quick",
                                input_type="number", required=False, minimum="0",
                                maximum=str(MAX_INTEGER), step="1",
                            ),
                            rx.text("Leave blank when stock is unknown.", size="2", color="gray"),
                            rx.button(
                                "Update stock", type="submit", variant="soft",
                                disabled=state.is_loading,
                                size="3",
                                style=CATALOG_SECONDARY_BUTTON_STYLE,
                            ),
                            spacing="3", align="start", width="100%",
                        ),
                        on_submit=state.update_stock, reset_on_submit=False, width="100%",
                    ),
                    size="3", width="100%",
                    style={**CATALOG_CARD_STYLE, "height": "auto"},
                ),
                rx.card(
                    rx.form(
                        rx.vstack(
                            rx.heading(f"Delete {label}", size="5", as_="h2"),
                            rx.text(
                                f"This permanently removes the selected {label} from the catalog.",
                                size="2",
                            ),
                            rx.el.label(
                                f"Enter the selected {label} ID to confirm",
                                html_for=f"{prefix}-confirm-id",
                                font_size="0.875rem",
                                font_weight="500",
                            ),
                            rx.input(
                                id=f"{prefix}-confirm-id", name="confirm_id", type="number",
                                min="1", max=str(MAX_INTEGER), step="1", required=True,
                                disabled=state.is_loading, width="100%",
                                size="3",
                                style=CATALOG_CONTROL_STYLE,
                            ),
                            rx.button(
                                f"Delete {label}", type="submit", color_scheme="red",
                                disabled=state.is_loading,
                                size="3",
                                style={
                                    **CATALOG_PRIMARY_BUTTON_STYLE,
                                    "background": "#8f232c",
                                    "border": "1px solid #b43b47",
                                    "&:not(:disabled):hover": {"background": "#a62b37"},
                                },
                            ),
                            spacing="3", align="start", width="100%",
                        ),
                        on_submit=state.delete_item, reset_on_submit=True, width="100%",
                    ),
                    size="3", width="100%",
                    style={**CATALOG_CARD_STYLE, "height": "auto"},
                ),
                spacing="4", width="100%",
            ),
        ),
        spacing="4", align="start", width="100%",
    )


def catalog_admin_page(
    state: type[CatalogAdminState],
    *,
    catalog_label: str,
    catalog_path: str,
    extra_fields: list[rx.Component],
) -> rx.Component:
    return rx.container(
        rx.color_mode.button(position="top-right"),
        rx.vstack(
            rx.flex(
                rx.link(
                    f"Back to {catalog_label}",
                    href=catalog_path,
                    display="inline-flex",
                    align_items="center",
                    style=CATALOG_SECONDARY_BUTTON_STYLE,
                ),
                rx.link(
                    "Account",
                    href="/account",
                    display="inline-flex",
                    align_items="center",
                    style=CATALOG_SECONDARY_BUTTON_STYLE,
                ),
                direction={"initial": "column", "sm": "row"},
                gap="0.75rem",
                min_height="4rem",
                padding_right="4rem",
                width="100%",
            ),
            rx.heading(
                f"Manage {catalog_label}",
                size={"initial": "7", "md": "8"},
                as_="h1",
            ),
            rx.text(
                f"Create, edit, and remove {state.ITEM_LABEL} catalog entries.",
                size={"initial": "4", "sm": "5"},
                color=rx.color("gray", 11), line_height="1.7",
            ),
            rx.cond(
                state.error_message != "",
                rx.callout(
                    state.error_message, icon="triangle-alert", color_scheme="red",
                    role="alert", width="100%",
                ),
            ),
            rx.cond(
                state.success_message != "",
                rx.callout(
                    state.success_message, icon="circle-check", color_scheme="green",
                    role="status", width="100%",
                ),
            ),
            rx.cond(
                state.is_loading,
                rx.hstack(
                    rx.spinner(size="3"), rx.text("Working..."),
                    align="center", role="status",
                ),
            ),
            rx.cond(
                AuthState.is_admin,
                _catalog_editor(state, extra_fields),
                rx.vstack(
                    rx.text(f"Log in with an administrator account to manage {catalog_label}."),
                    rx.link(
                        "Go to account", href="/account",
                        display="inline-flex", align_items="center",
                        style=CATALOG_SECONDARY_BUTTON_STYLE,
                    ),
                    spacing="3", align="start",
                ),
            ),
            spacing="5", align="start", width="100%",
        ),
        size="3", padding_top="2rem", padding_bottom="4rem",
    )