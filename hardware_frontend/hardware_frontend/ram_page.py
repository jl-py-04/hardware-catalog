"""Public RAM catalogue page, filters, and result cards."""

import reflex as rx

from .auth_state import AuthState
from .ram_state import (
    RAM_SORT_OPTIONS,
    RAMData,
    RAMState,
)
from .catalog_components import catalog_filter, catalog_input, catalog_select
from .catalog_styles import (
    CATALOG_CARD_STYLE,
    CATALOG_PRIMARY_BUTTON_STYLE,
    CATALOG_SECONDARY_BUTTON_STYLE,
)

def ram_filter(
    label: str,
    value: rx.Var[str],
    on_change: rx.EventHandler,
    **input_props,
) -> rx.Component:
    return catalog_input(
        label,
        value,
        on_change,
        disabled=RAMState.is_loading,
        **input_props,
    )


def ram_card(ram: rx.Var[RAMData]) -> rx.Component:
    return rx.card(
        rx.vstack(
            rx.cond(
                AuthState.is_admin,
                rx.text("RAM ID: ", ram.id, size="2", color="gray"),
            ),
            rx.text(
                ram.manufacturer,
                size="3",
                color="gray",
            ),
            rx.heading(
                ram.model,
                size="5",
                as_="h3",
            ),
            rx.cond(
                ram.price != None,
                rx.text(
                    "Price: €",
                    ram.price,
                    size="5",
                    weight="bold",
                ),
                rx.text("Price unavailable", color="gray"),
            ),
            rx.cond(
                ram.stock == None,
                rx.text("Stock unknown", color="gray"),
                rx.cond(
                    ram.stock == 0,
                    rx.text("Out of stock", color="red"),
                    rx.text(
                        "In stock: ",
                        ram.stock,
                        color="green",
                    ),
                ),
            ),
            rx.text("Memory type: ", ram.memory_type),
            rx.text("Modules: ", ram.modules),
            rx.text("Speed: ", ram.speed_mts, " MT/s"),
            rx.text("Capacity: ", ram.capacity_gb, " GB"),
            spacing="3",
            align="start",
            width="100%",
            min_width="0",
        ),
        size="3",
        width="100%",
        key=ram.id,
        style=CATALOG_CARD_STYLE,
    )


def ram_page() -> rx.Component:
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
                    "RAM",
                    size=rx.breakpoints(initial="7", md="8"),
                    as_="h1",
                    letter_spacing="-0.03em",
                ),
                rx.text(
                    "Explore memory kits for your next build.",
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
                        ram_filter(
                            "Manufacturer",
                            RAMState.manufacturer_search,
                            RAMState.set_manufacturer_search,
                        ),
                        ram_filter(
                            "Model",
                            RAMState.model_search,
                            RAMState.set_model_search,
                        ),
                        ram_filter(
                            "Memory type",
                            RAMState.memory_type_search,
                            RAMState.set_memory_type_search,
                            max_length=20,
                        ),
                        ram_filter(
                            "Modules",
                            RAMState.modules_search,
                            RAMState.set_modules_search,
                            type="number",
                            min=1,
                            step=1,
                        ),
                        ram_filter(
                            "Minimum capacity (GB)",
                            RAMState.min_capacity_search,
                            RAMState.set_min_capacity_search,
                            type="number",
                            min=1,
                            step=1,
                        ),
                        ram_filter(
                            "Minimum speed (MT/s)",
                            RAMState.min_speed_search,
                            RAMState.set_min_speed_search,
                            type="number",
                            min=1,
                            step=1,
                        ),
                        ram_filter(
                            "Minimum price (€)",
                            RAMState.min_price_search,
                            RAMState.set_min_price_search,
                            type="number",
                            min=0,
                            step="0.01",
                        ),
                        ram_filter(
                            "Maximum price (€)",
                            RAMState.max_price_search,
                            RAMState.set_max_price_search,
                            type="number",
                            min=0,
                            step="0.01",
                        ),
                        catalog_filter(
                            "Sort",
                            catalog_select(
                                ["Default"] + list(RAM_SORT_OPTIONS),
                                value=RAMState.sort_choice,
                                on_change=RAMState.set_sort_choice,
                                disabled=RAMState.is_loading,
                                label="Sort",
                            ),
                        ),
                        catalog_filter(
                            "Results per page",
                            catalog_select(
                                ["5", "10", "20"],
                                value=RAMState.page_size,
                                on_change=RAMState.set_page_size,
                                disabled=RAMState.is_loading,
                                label="Results per page",
                            ),
                        ),
                        columns=rx.breakpoints(initial="1", sm="2", lg="3"),
                        spacing="4",
                        width="100%",
                    ),
                    rx.checkbox(
                        "In stock only",
                        checked=RAMState.in_stock_only,
                        on_change=RAMState.set_in_stock_only,
                        disabled=RAMState.is_loading,
                    ),
                    rx.flex(
                        rx.button(
                            "Search RAM",
                            on_click=RAMState.load_ram,
                            disabled=RAMState.is_loading,
                            size="3",
                            style=CATALOG_PRIMARY_BUTTON_STYLE,
                        ),
                        rx.button(
                            "Reset filters",
                            on_click=RAMState.reset_filters,
                            disabled=RAMState.is_loading,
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
                RAMState.is_loading,
                rx.text("Loading RAM...", role="status"),
                rx.cond(
                    RAMState.error_message != "",
                    rx.text(
                        RAMState.error_message,
                        color="red",
                        role="alert",
                    ),
                    rx.vstack(
                        rx.heading(
                            "Results: ",
                            RAMState.total,
                            size="5",
                            as_="h2",
                        ),
                        rx.cond(
                            RAMState.ram_items.length() > 0,
                            rx.grid(
                                rx.foreach(
                                    RAMState.ram_items,
                                    ram_card,
                                ),
                                columns=rx.breakpoints(
                                    initial="1",
                                    sm="2",
                                    lg="3",
                                ),
                                spacing="4",
                                width="100%",
                            ),
                            rx.text("No RAM found."),
                        ),
                        rx.flex(
                            rx.button(
                                "Previous",
                                on_click=RAMState.previous_page,
                                disabled=(
                                    RAMState.is_loading
                                    | (RAMState.previous_offset == None)
                                ),
                                variant="soft",
                                size="3",
                                style=CATALOG_SECONDARY_BUTTON_STYLE,
                            ),
                            rx.text(
                                "Page ",
                                RAMState.page,
                                " of ",
                                RAMState.total_pages,
                            ),
                            rx.button(
                                "Next",
                                on_click=RAMState.next_page,
                                disabled=(
                                    RAMState.is_loading
                                    | (RAMState.next_offset == None)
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