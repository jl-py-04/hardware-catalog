"""Public CPU catalogue page, filters, and result cards."""

import reflex as rx

from .cpu_state import CPU_SORT_OPTIONS, CPUData, CPUState
from .auth_state import AuthState
from .catalog_components import catalog_filter, catalog_input, catalog_select
from .catalog_styles import (
    CATALOG_CARD_STYLE,
    CATALOG_PRIMARY_BUTTON_STYLE,
    CATALOG_SECONDARY_BUTTON_STYLE,
)


def cpu_card(cpu: rx.Var[CPUData]) -> rx.Component:
    return rx.card(
        rx.vstack(
            rx.cond(
                AuthState.is_admin,
                rx.text("CPU ID: ", cpu.id, size="2", color="gray"),
            ),
            rx.text(
                cpu.manufacturer,
                size="3",
                color="gray",
            ),
            rx.heading(
                cpu.model,
                size="5",
                as_="h3",
            ),
            rx.cond(
                cpu.price != None,
                rx.text(
                    "Price: €",
                    cpu.price,
                    size="5",
                    weight="bold",
                ),
                rx.text("Price unavailable", color="gray"),
            ),
            rx.cond(
                cpu.stock == None,
                rx.text("Stock unknown", color="gray"),
                rx.cond(
                    cpu.stock == 0,
                    rx.text("Out of stock", color="red"),
                    rx.text(
                        "In stock: ",
                        cpu.stock,
                        color="green",
                    ),
                ),
            ),
            rx.text(
                "Socket: ",
                rx.cond(
                    cpu.socket != None,
                    cpu.socket,
                    "Not specified",
                ),
            ),
            rx.text(
                "Cores: ",
                rx.cond(
                    cpu.cores != None,
                    cpu.cores,
                    "Not specified",
                ),
            ),
            rx.text(
                "Threads: ",
                rx.cond(
                    cpu.threads != None,
                    cpu.threads,
                    "Not specified",
                ),
            ),
            spacing="3",
            align="start",
            width="100%",
            min_width="0",
        ),
        size="3",
        width="100%",
        key=cpu.id,
        style=CATALOG_CARD_STYLE,
    )


def cpu_page() -> rx.Component:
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
                    "CPUs",
                    size=rx.breakpoints(initial="7", md="8"),
                    as_="h1",
                    letter_spacing="-0.03em",
                ),
                rx.text(
                    "Explore processors for your next build.",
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
                        catalog_input(
                            "Manufacturer",
                            CPUState.manufacturer_search,
                            CPUState.set_manufacturer_search,
                            disabled=CPUState.is_loading,
                            placeholder="Enter manufacturer...",
                            aria_label="Search by manufacturer",
                        ),
                        catalog_input(
                            "Model",
                            CPUState.model_search,
                            CPUState.set_model_search,
                            disabled=CPUState.is_loading,
                            placeholder="Enter model...",
                            aria_label="Search by model",
                        ),
                        catalog_input(
                            "Socket",
                            CPUState.socket_search,
                            CPUState.set_socket_search,
                            disabled=CPUState.is_loading,
                            placeholder="Enter socket...",
                            aria_label="Filter by socket",
                            max_length=30,
                        ),
                        catalog_input(
                            "Minimum cores",
                            CPUState.min_cores_search,
                            CPUState.set_min_cores_search,
                            disabled=CPUState.is_loading,
                            placeholder="Enter minimum cores...",
                            aria_label="Filter by minimum cores",
                            type="number",
                            min=1,
                            step=1,
                        ),
                        catalog_input(
                            "Minimum price (€)",
                            CPUState.min_price_search,
                            CPUState.set_min_price_search,
                            disabled=CPUState.is_loading,
                            placeholder="Enter minimum price...",
                            aria_label="Filter by minimum price",
                            type="number",
                            min=0,
                            step="0.01",
                        ),
                        catalog_input(
                            "Maximum price (€)",
                            CPUState.max_price_search,
                            CPUState.set_max_price_search,
                            disabled=CPUState.is_loading,
                            placeholder="Enter maximum price...",
                            aria_label="Filter by maximum price",
                            type="number",
                            min=0,
                            step="0.01",
                        ),
                        catalog_filter(
                            "Sort",
                            catalog_select(
                                ["Default"] + list(CPU_SORT_OPTIONS),
                                value=CPUState.sort_choice,
                                on_change=CPUState.set_sort_choice,
                                disabled=CPUState.is_loading,
                                label="Sort",
                            ),
                        ),
                        catalog_filter(
                            "Results per page",
                            catalog_select(
                                ["5", "10", "20"],
                                value=CPUState.page_size,
                                on_change=CPUState.set_page_size,
                                disabled=CPUState.is_loading,
                                label="Results per page",
                            ),
                        ),
                        columns=rx.breakpoints(initial="1", sm="2", lg="3"),
                        spacing="4",
                        width="100%",                                            
                    ),
                    rx.checkbox(
                        "In stock only",
                        checked=CPUState.in_stock_only,
                        on_change=CPUState.set_in_stock_only,
                        disabled=CPUState.is_loading,
                    ),
                    rx.flex(
                        rx.button(
                            "Search CPUs",
                            on_click=CPUState.load_cpus,
                            disabled=CPUState.is_loading,
                            size="3",
                            style=CATALOG_PRIMARY_BUTTON_STYLE,
                        ),
                        rx.button(
                            "Reset filters",
                            on_click=CPUState.reset_filters,
                            disabled=CPUState.is_loading,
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
                CPUState.is_loading,
                rx.text("Loading CPUs...", role="status"),
                rx.cond(
                    CPUState.error_message != "",
                    rx.text(
                        CPUState.error_message,
                        color="red",
                        role="alert",
                    ),
                    rx.vstack(
                        rx.heading(
                            "Results: ",
                            CPUState.total,
                            size="5",
                            as_="h2",
                        ),
                        rx.cond(
                            CPUState.cpus.length() > 0,
                            rx.grid(
                                rx.foreach(
                                    CPUState.cpus,
                                    cpu_card,
                                ),
                                columns=rx.breakpoints(
                                    initial="1",
                                    sm="2",
                                    lg="3",
                                ),
                                spacing="4",
                                width="100%",
                            ),
                            rx.text("No CPUs found."),
                        ),
                        rx.flex(
                            rx.button(
                                "Previous",
                                on_click=CPUState.previous_page,
                                disabled=(
                                    CPUState.is_loading
                                    | (CPUState.previous_offset == None)
                                ),
                                variant="soft",
                                size="3",
                                style=CATALOG_SECONDARY_BUTTON_STYLE,
                            ),
                            rx.text(
                                "Page ",
                                CPUState.page,
                                " of ",
                                CPUState.total_pages,
                            ),
                            rx.button(
                                "Next",
                                on_click=CPUState.next_page,
                                disabled=(
                                    CPUState.is_loading
                                    | (CPUState.next_offset == None)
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