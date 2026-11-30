"""Public storage catalogue page, filters, and result cards."""

import reflex as rx

from .auth_state import AuthState
from .storage_state import (
    STORAGE_SORT_OPTIONS,
    StorageData,
    StorageState,
)
from .catalog_components import catalog_filter, catalog_input, catalog_select
from .catalog_styles import (
    CATALOG_CARD_STYLE,
    CATALOG_PRIMARY_BUTTON_STYLE,
    CATALOG_SECONDARY_BUTTON_STYLE,
)


def storage_filter(
    label: str,
    value: rx.Var[str],
    on_change: rx.EventHandler,
    **input_props,
) -> rx.Component:
    return catalog_input(
        label,
        value,
        on_change,
        disabled=StorageState.is_loading,
        **input_props,
    )


def storage_card(storage: rx.Var[StorageData]) -> rx.Component:
    return rx.card(
        rx.vstack(
            rx.cond(
                AuthState.is_admin,
                rx.text("Storage ID: ", storage.id, size="2", color="gray"),
            ),
            rx.text(
                storage.manufacturer,
                size="3",
                color="gray",
            ),
            rx.heading(
                storage.model,
                size="5",
                as_="h3",
            ),
            rx.cond(
                storage.price != None,
                rx.text(
                    "Price: €",
                    storage.price,
                    size="5",
                    weight="bold",
                ),
                rx.text("Price unavailable", color="gray"),
            ),
            rx.cond(
                storage.stock == None,
                rx.text("Stock unknown", color="gray"),
                rx.cond(
                    storage.stock == 0,
                    rx.text("Out of stock", color="red"),
                    rx.text(
                        "In stock: ",
                        storage.stock,
                        color="green",
                    ),
                ),
            ),
            rx.text("Type: ", storage.storage_type),
            rx.text("Interface: ", storage.interface),
            rx.text("Form factor: ", storage.form_factor),
            rx.text("Capacity: ", storage.capacity_gb, " GB"),
            rx.cond(
                storage.read_speed_mbps != None,
                rx.text(
                    "Read speed: ",
                    storage.read_speed_mbps,
                    " MB/s",
                ),
                rx.text("Read speed: Not specified", color="gray"),
            ),
            rx.cond(
                storage.write_speed_mbps != None,
                rx.text(
                    "Write speed: ",
                    storage.write_speed_mbps,
                    " MB/s",
                ),
                rx.text("Write speed: Not specified", color="gray"),
            ),
            spacing="3",
            align="start",
            width="100%",
            min_width="0",
        ),
        size="3",
        width="100%",
        key=storage.id,
        style=CATALOG_CARD_STYLE,
    )


def storage_page() -> rx.Component:
    return rx.container(
        rx.color_mode.button(position="top-right"),
        rx.vstack(
            rx.box(
                rx.link(
                    "Back to categories",
                    href="/",
                    display="inline-flex",
                    align_items="center",
                    underline="none",
                    style=CATALOG_SECONDARY_BUTTON_STYLE,
                ),
                min_height="4rem",
                padding_right="4rem",
                width="100%",
            ),
            rx.vstack(
                rx.heading(
                    "Storage",
                    size=rx.breakpoints(initial="7", md="8"),
                    as_="h1",
                    letter_spacing="-0.03em",
                ),
                rx.text(
                    "Explore SSDs and hard drives for your next build.",
                    size=rx.breakpoints(initial="4", sm="5"),
                    color=rx.color("gray", 11),
                    line_height="1.7",
                ),
                spacing="3",
                align="start",
                width="100%",
            ),
            rx.card(
                rx.vstack(
                    rx.heading("Filters", size="5", as_="h2"),
                    rx.grid(
                        storage_filter(
                            "Manufacturer",
                            StorageState.manufacturer_search,
                            StorageState.set_manufacturer_search,
                        ),
                        storage_filter(
                            "Model",
                            StorageState.model_search,
                            StorageState.set_model_search,
                        ),
                        storage_filter(
                            "Storage type (SSD/HDD)",
                            StorageState.storage_type_search,
                            StorageState.set_storage_type_search,
                            max_length=10,
                        ),
                        storage_filter(
                            "Interface",
                            StorageState.interface_search,
                            StorageState.set_interface_search,
                            max_length=30,
                        ),
                        storage_filter(
                            "Form factor",
                            StorageState.form_factor_search,
                            StorageState.set_form_factor_search,
                            max_length=30,
                        ),
                        storage_filter(
                            "Minimum capacity (GB)",
                            StorageState.min_capacity_search,
                            StorageState.set_min_capacity_search,
                            type="number",
                            min=1,
                            step=1,
                        ),
                        storage_filter(
                            "Minimum read speed (MB/s)",
                            StorageState.min_read_speed_search,
                            StorageState.set_min_read_speed_search,
                            type="number",
                            min=1,
                            step=1,
                        ),
                        storage_filter(
                            "Minimum write speed (MB/s)",
                            StorageState.min_write_speed_search,
                            StorageState.set_min_write_speed_search,
                            type="number",
                            min=1,
                            step=1,
                        ),
                        storage_filter(
                            "Minimum price (€)",
                            StorageState.min_price_search,
                            StorageState.set_min_price_search,
                            type="number",
                            min=0,
                            step="0.01",
                        ),
                        storage_filter(
                            "Maximum price (€)",
                            StorageState.max_price_search,
                            StorageState.set_max_price_search,
                            type="number",
                            min=0,
                            step="0.01",
                        ),
                        catalog_filter(
                            "Sort",
                            catalog_select(
                                ["Default"] + list(STORAGE_SORT_OPTIONS),
                                value=StorageState.sort_choice,
                                on_change=StorageState.set_sort_choice,
                                disabled=StorageState.is_loading,
                                label="Sort",
                            ),
                        ),
                        catalog_filter(
                            "Results per page",
                            catalog_select(
                                ["5", "10", "20"],
                                value=StorageState.page_size,
                                on_change=StorageState.set_page_size,
                                disabled=StorageState.is_loading,
                                label="Results per page",
                            ),
                        ),
                        columns=rx.breakpoints(initial="1", sm="2", lg="3"),
                        spacing="4",
                        width="100%",
                    ),
                    rx.checkbox(
                        "In stock only",
                        checked=StorageState.in_stock_only,
                        on_change=StorageState.set_in_stock_only,
                        disabled=StorageState.is_loading,
                    ),
                    rx.flex(
                        rx.button(
                            "Search Storage",
                            on_click=StorageState.load_storage,
                            disabled=StorageState.is_loading,
                            size="3",
                            style=CATALOG_PRIMARY_BUTTON_STYLE,
                        ),
                        rx.button(
                            "Reset filters",
                            on_click=StorageState.reset_filters,
                            disabled=StorageState.is_loading,
                            variant="soft",
                            size="3",
                            style=CATALOG_SECONDARY_BUTTON_STYLE,
                        ),
                        gap="3",
                        wrap="wrap",
                    ),
                    spacing="5",
                    align="start",
                    width="100%",
                ),
                size="3",
                width="100%",
                style=CATALOG_CARD_STYLE,
            ),
            rx.cond(
                StorageState.is_loading,
                rx.text("Loading Storage...", role="status"),
                rx.cond(
                    StorageState.error_message != "",
                    rx.text(
                        StorageState.error_message,
                        color="red",
                        role="alert",
                    ),
                    rx.vstack(
                        rx.heading(
                            "Results: ",
                            StorageState.total,
                            size="5",
                            as_="h2",
                        ),
                        rx.cond(
                            StorageState.storage_items.length() > 0,
                            rx.grid(
                                rx.foreach(
                                    StorageState.storage_items,
                                    storage_card,
                                ),
                                columns=rx.breakpoints(
                                    initial="1",
                                    sm="2",
                                    lg="3",
                                ),
                                spacing="4",
                                width="100%",
                            ),
                            rx.text("No Storage found."),
                        ),
                        rx.flex(
                            rx.button(
                                "Previous",
                                on_click=StorageState.previous_page,
                                disabled=(
                                    StorageState.is_loading
                                    | (StorageState.previous_offset == None)
                                ),
                                variant="soft",
                                size="3",
                                style=CATALOG_SECONDARY_BUTTON_STYLE,
                            ),
                            rx.text(
                                "Page ",
                                StorageState.page,
                                " of ",
                                StorageState.total_pages,
                            ),
                            rx.button(
                                "Next",
                                on_click=StorageState.next_page,
                                disabled=(
                                    StorageState.is_loading
                                    | (StorageState.next_offset == None)
                                ),
                                variant="soft",
                                size="3",
                                style=CATALOG_SECONDARY_BUTTON_STYLE,
                            ),
                            align="center",
                            gap="3",
                            wrap="wrap",
                        ),
                        spacing="4",
                        align="start",
                        width="100%",
                    ),
                ),
            ),
            spacing="6",
            align="start",
            width="100%",
        ),
        size="4",
        padding_top="2rem",
        padding_bottom="4rem",
    )