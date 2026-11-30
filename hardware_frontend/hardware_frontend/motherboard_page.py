"""Public motherboard catalogue page, filters, and result cards."""

import reflex as rx

from .auth_state import AuthState
from .motherboard_state import (
    MOTHERBOARD_SORT_OPTIONS,
    MotherboardData,
    MotherboardState,
)
from .catalog_components import catalog_filter, catalog_input, catalog_select
from .catalog_styles import (
    CATALOG_CARD_STYLE,
    CATALOG_PRIMARY_BUTTON_STYLE,
    CATALOG_SECONDARY_BUTTON_STYLE,
)


def motherboard_filter(
    label: str,
    value: rx.Var[str],
    on_change: rx.EventHandler,
    **input_props,
) -> rx.Component:
    return catalog_input(
        label,
        value,
        on_change,
        disabled=MotherboardState.is_loading,
        **input_props,
    )


def motherboard_card(
    motherboard: rx.Var[MotherboardData],
) -> rx.Component:
    return rx.card(
        rx.vstack(
            rx.cond(
                AuthState.is_admin,
                rx.text("Motherboard ID: ", motherboard.id, size="2", color="gray"),
            ),
            rx.text(
                motherboard.manufacturer,
                size="3",
                color="gray",
            ),
            rx.heading(
                motherboard.model,
                size="5",
                as_="h3",
            ),
            rx.cond(
                motherboard.price != None,
                rx.text(
                    "Price: €",
                    motherboard.price,
                    size="5",
                    weight="bold",
                ),
                rx.text("Price unavailable", color="gray"),
            ),
            rx.cond(
                motherboard.stock == None,
                rx.text("Stock unknown", color="gray"),
                rx.cond(
                    motherboard.stock == 0,
                    rx.text("Out of stock", color="red"),
                    rx.text(
                        "In stock: ",
                        motherboard.stock,
                        color="green",
                    ),
                ),
            ),
            rx.text("Socket: ", motherboard.socket),
            rx.text("Chipset: ", motherboard.chipset),
            rx.text("Form factor: ", motherboard.form_factor),
            rx.text("Memory type: ", motherboard.memory_type),
            rx.text("Memory slots: ", motherboard.memory_slots),
            rx.text(
                "Maximum supported RAM: ",
                motherboard.max_memory_gb,
                " GB",
            ),
            spacing="3",
            align="start",
            width="100%",
            min_width="0",
        ),
        size="3",
        width="100%",
        key=motherboard.id,
        style=CATALOG_CARD_STYLE,
    )


def motherboard_page() -> rx.Component:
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
                    "Motherboards",
                    size=rx.breakpoints(initial="7", md="8"),
                    as_="h1",
                    letter_spacing="-0.03em",
                ),
                rx.text(
                    "Explore motherboards for your next build.",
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
                        motherboard_filter(
                            "Manufacturer",
                            MotherboardState.manufacturer_search,
                            MotherboardState.set_manufacturer_search,
                        ),
                        motherboard_filter(
                            "Model",
                            MotherboardState.model_search,
                            MotherboardState.set_model_search,
                        ),
                        motherboard_filter(
                            "Socket",
                            MotherboardState.socket_search,
                            MotherboardState.set_socket_search,
                            max_length=30,
                        ),
                        motherboard_filter(
                            "Chipset",
                            MotherboardState.chipset_search,
                            MotherboardState.set_chipset_search,
                            max_length=50,
                        ),
                        motherboard_filter(
                            "Form factor",
                            MotherboardState.form_factor_search,
                            MotherboardState.set_form_factor_search,
                            max_length=30,
                        ),
                        motherboard_filter(
                            "Memory type",
                            MotherboardState.memory_type_search,
                            MotherboardState.set_memory_type_search,
                            max_length=20,
                        ),
                        motherboard_filter(
                            "Minimum memory slots",
                            MotherboardState.min_memory_slots_search,
                            MotherboardState.set_min_memory_slots_search,
                            type="number",
                            min=1,
                            step=1,
                        ),
                        motherboard_filter(
                            "Minimum supported RAM capacity (GB)",
                            MotherboardState.min_max_memory_search,
                            MotherboardState.set_min_max_memory_search,
                            type="number",
                            min=1,
                            step=1,
                        ),
                        motherboard_filter(
                            "Minimum price (€)",
                            MotherboardState.min_price_search,
                            MotherboardState.set_min_price_search,
                            type="number",
                            min=0,
                            step="0.01",
                        ),
                        motherboard_filter(
                            "Maximum price (€)",
                            MotherboardState.max_price_search,
                            MotherboardState.set_max_price_search,
                            type="number",
                            min=0,
                            step="0.01",
                        ),
                        catalog_filter(
                            "Sort",
                            catalog_select(
                                ["Default"] + list(MOTHERBOARD_SORT_OPTIONS),
                                value=MotherboardState.sort_choice,
                                on_change=MotherboardState.set_sort_choice,
                                disabled=MotherboardState.is_loading,
                                label="Sort",
                            ),
                        ),
                        catalog_filter(
                            "Results per page",
                            catalog_select(
                                ["5", "10", "20"],
                                value=MotherboardState.page_size,
                                on_change=MotherboardState.set_page_size,
                                disabled=MotherboardState.is_loading,
                                label="Results per page",
                            ),
                        ),
                        columns=rx.breakpoints(initial="1", sm="2", lg="3"),
                        spacing="4",
                        width="100%",
                    ),
                    rx.checkbox(
                        "In stock only",
                        checked=MotherboardState.in_stock_only,
                        on_change=MotherboardState.set_in_stock_only,
                        disabled=MotherboardState.is_loading,
                    ),
                    rx.flex(
                        rx.button(
                            "Search Motherboards",
                            on_click=MotherboardState.load_motherboards,
                            disabled=MotherboardState.is_loading,
                            size="3",
                            style=CATALOG_PRIMARY_BUTTON_STYLE,
                        ),
                        rx.button(
                            "Reset filters",
                            on_click=MotherboardState.reset_filters,
                            disabled=MotherboardState.is_loading,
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
                MotherboardState.is_loading,
                rx.text("Loading motherboards...", role="status"),
                rx.cond(
                    MotherboardState.error_message != "",
                    rx.text(
                        MotherboardState.error_message,
                        color="red",
                        role="alert",
                    ),
                    rx.vstack(
                        rx.heading(
                            "Results: ",
                            MotherboardState.total,
                            size="5",
                            as_="h2",
                        ),
                        rx.cond(
                            MotherboardState.motherboards.length() > 0,
                            rx.grid(
                                rx.foreach(
                                    MotherboardState.motherboards,
                                    motherboard_card,
                                ),
                                columns=rx.breakpoints(
                                    initial="1",
                                    sm="2",
                                    lg="3",
                                ),
                                spacing="4",
                                width="100%",
                            ),
                            rx.text("No motherboards found."),
                        ),
                        rx.flex(
                            rx.button(
                                "Previous",
                                on_click=MotherboardState.previous_page,
                                disabled=(
                                    MotherboardState.is_loading
                                    | (MotherboardState.previous_offset == None)
                                ),
                                variant="soft",
                                size="3",
                                style=CATALOG_SECONDARY_BUTTON_STYLE,
                            ),
                            rx.text(
                                "Page ",
                                MotherboardState.page,
                                " of ",
                                MotherboardState.total_pages,
                            ),
                            rx.button(
                                "Next",
                                on_click=MotherboardState.next_page,
                                disabled=(
                                    MotherboardState.is_loading
                                    | (MotherboardState.next_offset == None)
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