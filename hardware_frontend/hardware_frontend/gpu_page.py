"""Public GPU catalogue page, filters, and result cards."""

import reflex as rx

from .gpu_state import GPUData, GPUState, GPU_SORT_OPTIONS
from .auth_state import AuthState
from .catalog_components import catalog_filter, catalog_input, catalog_select
from .catalog_styles import (
    CATALOG_CARD_STYLE,
    CATALOG_PRIMARY_BUTTON_STYLE,
    CATALOG_SECONDARY_BUTTON_STYLE,
)


def gpu_card(gpu: rx.Var[GPUData]) -> rx.Component:
    return rx.card(
        rx.vstack(
            rx.cond(
                AuthState.is_admin,
                rx.text("GPU ID: ", gpu.id, size="2", color="gray"),
            ),
            rx.text(
                gpu.manufacturer,
                size="3",
                color="gray",
            ),
            rx.heading(
                gpu.model,
                size="5",
                as_="h3",
            ),
            rx.cond(
                gpu.price != None,
                rx.text(
                    "Price: €",
                    gpu.price,
                    size="5",
                    weight="bold",
                ),
                rx.text("Price unavailable", color="gray"),
            ),
            rx.cond(
                gpu.stock == None,
                rx.text("Stock unknown", color="gray"),
                rx.cond(
                    gpu.stock == 0,
                    rx.text("Out of stock", color="red"),
                    rx.text(
                        "In stock: ",
                        gpu.stock,
                        color="green",
                    ),
                ),
            ),
            rx.text(
                "VRAM: ",
                rx.cond(
                    gpu.vram_gb != None,
                    rx.text.span(gpu.vram_gb, " GB"),
                    "Not specified",
                ),
            ),
            rx.text(
                "Power: ",
                rx.cond(
                    gpu.power_watts != None,
                    rx.text.span(gpu.power_watts, " W"),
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
        key=gpu.id,
        style=CATALOG_CARD_STYLE,
    )


def gpu_page() -> rx.Component:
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
                    "GPUs",
                    size=rx.breakpoints(initial="7", md="8"),
                    as_="h1",
                    letter_spacing="-0.03em",
                ),
                rx.text(
                    "Explore graphics cards for your next build.",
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
                            GPUState.manufacturer_search,
                            GPUState.set_manufacturer_search,
                            disabled=GPUState.is_loading,
                            placeholder="Enter manufacturer...",
                            aria_label="Search by manufacturer",
                        ),
                        catalog_input(
                            "Model",
                            GPUState.model_search,
                            GPUState.set_model_search,
                            disabled=GPUState.is_loading,
                            placeholder="Enter model...",
                            aria_label="Search by model",
                        ),
                        catalog_input(
                            "Minimum VRAM (GB)",
                            GPUState.min_vram_search,
                            GPUState.set_min_vram_search,
                            disabled=GPUState.is_loading,
                            placeholder="Enter minimum VRAM...",
                            aria_label="Filter by minimum VRAM",
                            type="number",
                            min=1,
                            step=1,
                        ),
                        catalog_input(
                            "Maximum power (W)",
                            GPUState.max_power_search,
                            GPUState.set_max_power_search,
                            disabled=GPUState.is_loading,
                            placeholder="Enter maximum power...",
                            aria_label="Filter by maximum power",
                            type="number",
                            min=1,
                            step=1,
                        ),
                        catalog_input(
                            "Minimum price (€)",
                            GPUState.min_price_search,
                            GPUState.set_min_price_search,
                            disabled=GPUState.is_loading,
                            placeholder="Enter minimum price...",
                            aria_label="Filter by minimum price",
                            type="number",
                            min=0,
                            step="0.01",
                        ),
                        catalog_input(
                            "Maximum price (€)",
                            GPUState.max_price_search,
                            GPUState.set_max_price_search,
                            disabled=GPUState.is_loading,
                            placeholder="Enter maximum price...",
                            aria_label="Filter by maximum price",
                            type="number",
                            min=0,
                            step="0.01",
                        ),
                        catalog_filter(
                            "Sort",
                            catalog_select(
                                ["Default"] + list(GPU_SORT_OPTIONS),
                                value=GPUState.sort_choice,
                                on_change=GPUState.set_sort_choice,
                                disabled=GPUState.is_loading,
                                label="Sort",
                            ),
                        ),
                        catalog_filter(
                            "Results per page",
                            catalog_select(
                                ["5", "10", "20"],
                                value=GPUState.page_size,
                                on_change=GPUState.set_page_size,
                                disabled=GPUState.is_loading,
                                label="Results per page",
                            ),
                        ),
                        columns=rx.breakpoints(initial="1", sm="2", lg="3"),
                        spacing="4",
                        width="100%",                      
                    ),
                    rx.checkbox(
                        "In stock only",
                        checked=GPUState.in_stock_only,
                        on_change=GPUState.set_in_stock_only,
                        disabled=GPUState.is_loading,
                    ),
                    rx.flex(
                        rx.button(
                            "Search GPUs",
                            on_click=GPUState.load_gpus,
                            disabled=GPUState.is_loading,
                            size="3",
                            style=CATALOG_PRIMARY_BUTTON_STYLE,
                        ),
                        rx.button(
                            "Reset filters",
                            on_click=GPUState.reset_filters,
                            disabled=GPUState.is_loading,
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
                GPUState.is_loading,
                rx.text("Loading GPUs...", role="status"),
                rx.cond(
                    GPUState.error_message != "",
                    rx.text(
                        GPUState.error_message,
                        color="red",
                        role="alert",
                    ),
                    rx.vstack(
                        rx.heading(
                            "Results: ",
                            GPUState.total,
                            size="5",
                            as_="h2",
                        ),
                        rx.cond(
                            GPUState.gpus.length() > 0,
                            rx.grid(
                                rx.foreach(
                                    GPUState.gpus,
                                    gpu_card,
                                ),
                                columns=rx.breakpoints(
                                    initial="1",
                                    sm="2",
                                    lg="3",
                                ),
                                spacing="4",
                                width="100%",
                            ),
                            rx.text("No GPUs found."),
                        ),
                        rx.flex(
                            rx.button(
                                "Previous",
                                on_click=GPUState.previous_page,
                                disabled=(
                                    GPUState.is_loading
                                    | (GPUState.previous_offset == None)
                                ),
                                variant="soft",
                                size="3",
                                style=CATALOG_SECONDARY_BUTTON_STYLE,
                            ),
                            rx.text(
                                "Page ",
                                GPUState.page,
                                " of ",
                                GPUState.total_pages,
                            ),
                            rx.button(
                                "Next",
                                on_click=GPUState.next_page,
                                disabled=(
                                    GPUState.is_loading
                                    | (GPUState.next_offset == None)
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