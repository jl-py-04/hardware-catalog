"""Public CPU cooler catalogue page, filters, and result cards."""

import reflex as rx

from .auth_state import AuthState
from .cpu_cooler_state import (
    CPU_COOLER_SORT_OPTIONS,
    CPUCoolerData,
    CPUCoolerState,
)
from .catalog_components import catalog_filter, catalog_input, catalog_select
from .catalog_styles import (
    CATALOG_CARD_STYLE,
    CATALOG_PRIMARY_BUTTON_STYLE,
    CATALOG_SECONDARY_BUTTON_STYLE,
)


def cpu_cooler_filter(
    label: str,
    value: rx.Var[str],
    on_change: rx.EventHandler,
    **input_props,
) -> rx.Component:
    return catalog_input(
        label,
        value,
        on_change,
        disabled=CPUCoolerState.is_loading,
        **input_props,
    )


def cpu_cooler_card(
    cpu_cooler: rx.Var[CPUCoolerData],
) -> rx.Component:
    return rx.card(
        rx.vstack(
            rx.cond(
                AuthState.is_admin,
                rx.text("CPU cooler ID: ", cpu_cooler.id, size="2", color="gray"),
            ),
            rx.text(
                cpu_cooler.manufacturer,
                size="3",
                color="gray",
            ),
            rx.heading(
                cpu_cooler.model,
                size="5",
                as_="h3",
            ),
            rx.cond(
                cpu_cooler.price != None,
                rx.text(
                    "Price: €",
                    cpu_cooler.price,
                    size="5",
                    weight="bold",
                ),
                rx.text("Price unavailable", color="gray"),
            ),
            rx.cond(
                cpu_cooler.stock == None,
                rx.text("Stock unknown", color="gray"),
                rx.cond(
                    cpu_cooler.stock == 0,
                    rx.text("Out of stock", color="red"),
                    rx.text(
                        "In stock: ",
                        cpu_cooler.stock,
                        color="green",
                    ),
                ),
            ),
            rx.text("Cooler type: ", cpu_cooler.cooler_type),
            rx.text(
                "Supported sockets: ",
                cpu_cooler.supported_sockets.join(", "),
            ),
            rx.cond(
                cpu_cooler.cooler_type.lower() == "air",
                rx.cond(
                    cpu_cooler.height_mm != None,
                    rx.text(
                        "Cooler height: ",
                        cpu_cooler.height_mm,
                        " mm",
                    ),
                    rx.text("Cooler height: Not specified", color="gray"),
                ),
                rx.cond(
                    cpu_cooler.cooler_type.lower() == "aio",
                    rx.cond(
                        cpu_cooler.radiator_size_mm != None,
                        rx.text(
                            "Radiator size: ",
                            cpu_cooler.radiator_size_mm,
                            " mm",
                        ),
                        rx.text("Radiator size: Not specified", color="gray"),
                    ),
                    rx.text("Dimensions: Not specified", color="gray"),
                ),
            ),
            spacing="3",
            align="start",
            width="100%",
            min_width="0",
        ),
        size="3",
        width="100%",
        key=cpu_cooler.id,
        style=CATALOG_CARD_STYLE,
    )


def cpu_cooler_page() -> rx.Component:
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
                    "CPU Coolers",
                    size=rx.breakpoints(initial="7", md="8"),
                    as_="h1",
                    letter_spacing="-0.03em",
                ),
                rx.text(
                    "Explore CPU coolers for your next build.",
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
                        cpu_cooler_filter(
                            "Manufacturer",
                            CPUCoolerState.manufacturer_search,
                            CPUCoolerState.set_manufacturer_search,
                        ),
                        cpu_cooler_filter(
                            "Model",
                            CPUCoolerState.model_search,
                            CPUCoolerState.set_model_search,
                        ),
                        cpu_cooler_filter(
                            "Cooler type (Air or AIO)",
                            CPUCoolerState.cooler_type_search,
                            CPUCoolerState.set_cooler_type_search,
                            max_length=10,
                        ),
                        cpu_cooler_filter(
                            "Socket",
                            CPUCoolerState.socket_search,
                            CPUCoolerState.set_socket_search,
                            max_length=30,
                        ),
                        cpu_cooler_filter(
                            "Maximum cooler height (mm)",
                            CPUCoolerState.max_height_mm_search,
                            CPUCoolerState.set_max_height_mm_search,
                            type="number",
                            min=1,
                            step=1,
                        ),
                        cpu_cooler_filter(
                            "Radiator size (mm, exact)",
                            CPUCoolerState.radiator_size_mm_search,
                            CPUCoolerState.set_radiator_size_mm_search,
                            type="number",
                            min=1,
                            step=1,
                        ),
                        cpu_cooler_filter(
                            "Minimum price (€)",
                            CPUCoolerState.min_price_search,
                            CPUCoolerState.set_min_price_search,
                            type="number",
                            min=0,
                            step="0.01",
                        ),
                        cpu_cooler_filter(
                            "Maximum price (€)",
                            CPUCoolerState.max_price_search,
                            CPUCoolerState.set_max_price_search,
                            type="number",
                            min=0,
                            step="0.01",
                        ),
                        catalog_filter(
                            "Sort",
                            catalog_select(
                                ["Default"] + list(CPU_COOLER_SORT_OPTIONS),
                                value=CPUCoolerState.sort_choice,
                                on_change=CPUCoolerState.set_sort_choice,
                                disabled=CPUCoolerState.is_loading,
                                label="Sort",
                            ),
                        ),
                        catalog_filter(
                            "Results per page",
                            catalog_select(
                                ["5", "10", "20"],
                                value=CPUCoolerState.page_size,
                                on_change=CPUCoolerState.set_page_size,
                                disabled=CPUCoolerState.is_loading,
                                label="Results per page",
                            ),
                        ),
                        columns=rx.breakpoints(initial="1", sm="2", lg="3"),
                        spacing="4",
                        width="100%",
                    ),
                    rx.checkbox(
                        "In stock only",
                        checked=CPUCoolerState.in_stock_only,
                        on_change=CPUCoolerState.set_in_stock_only,
                        disabled=CPUCoolerState.is_loading,
                    ),
                    rx.flex(
                        rx.button(
                            "Search CPU Coolers",
                            on_click=CPUCoolerState.load_cpu_coolers,
                            disabled=CPUCoolerState.is_loading,
                            size="3",
                            style=CATALOG_PRIMARY_BUTTON_STYLE,
                        ),
                        rx.button(
                            "Reset filters",
                            on_click=CPUCoolerState.reset_filters,
                            disabled=CPUCoolerState.is_loading,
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
                CPUCoolerState.is_loading,
                rx.text("Loading CPU coolers...", role="status"),
                rx.cond(
                    CPUCoolerState.error_message != "",
                    rx.text(
                        CPUCoolerState.error_message,
                        color="red",
                        role="alert",
                    ),
                    rx.vstack(
                        rx.heading(
                            "Results: ",
                            CPUCoolerState.total,
                            size="5",
                            as_="h2",
                        ),
                        rx.cond(
                            CPUCoolerState.cpu_coolers.length() > 0,
                            rx.grid(
                                rx.foreach(
                                    CPUCoolerState.cpu_coolers,
                                    cpu_cooler_card,
                                ),
                                columns=rx.breakpoints(
                                    initial="1",
                                    sm="2",
                                    lg="3",
                                ),
                                spacing="4",
                                width="100%",
                            ),
                            rx.text("No CPU coolers found."),
                        ),
                        rx.flex(
                            rx.button(
                                "Previous",
                                on_click=CPUCoolerState.previous_page,
                                disabled=(
                                    CPUCoolerState.is_loading
                                    | (CPUCoolerState.previous_offset == None)
                                ),
                                variant="soft",
                                size="3",
                                style=CATALOG_SECONDARY_BUTTON_STYLE,
                            ),
                            rx.text(
                                "Page ",
                                CPUCoolerState.page,
                                " of ",
                                CPUCoolerState.total_pages,
                            ),
                            rx.button(
                                "Next",
                                on_click=CPUCoolerState.next_page,
                                disabled=(
                                    CPUCoolerState.is_loading
                                    | (CPUCoolerState.next_offset == None)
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