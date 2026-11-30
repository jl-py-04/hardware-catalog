"""Public case catalogue page, filters, and result cards."""

import reflex as rx

from .auth_state import AuthState
from .case_state import (
    CASE_SORT_OPTIONS,
    CaseData,
    CaseState,
)
from .catalog_components import catalog_filter, catalog_input, catalog_select
from .catalog_styles import (
    CATALOG_CARD_STYLE,
    CATALOG_PRIMARY_BUTTON_STYLE,
    CATALOG_SECONDARY_BUTTON_STYLE,
)


def case_filter(
    label: str,
    value: rx.Var[str],
    on_change: rx.EventHandler,
    **input_props,
) -> rx.Component:
    return catalog_input(
        label,
        value,
        on_change,
        disabled=CaseState.is_loading,
        **input_props,
    )


def case_card(case: rx.Var[CaseData]) -> rx.Component:
    return rx.card(
        rx.vstack(
            rx.cond(
                AuthState.is_admin,
                rx.text("Case ID: ", case.id, size="2", color="gray"),
            ),
            rx.text(
                case.manufacturer,
                size="3",
                color="gray",
            ),
            rx.heading(
                case.model,
                size="5",
                as_="h3",
            ),
            rx.cond(
                case.price != None,
                rx.text(
                    "Price: €",
                    case.price,
                    size="5",
                    weight="bold",
                ),
                rx.text("Price unavailable", color="gray"),
            ),
            rx.cond(
                case.stock == None,
                rx.text("Stock unknown", color="gray"),
                rx.cond(
                    case.stock == 0,
                    rx.text("Out of stock", color="red"),
                    rx.text(
                        "In stock: ",
                        case.stock,
                        color="green",
                    ),
                ),
            ),
            rx.text("Case type: ", case.case_type),
            rx.text(
                "Supported motherboards: ",
                case.motherboard_form_factors.join(", "),
            ),
            rx.text(
                "Supported power supplies: ",
                case.psu_form_factors.join(", "),
            ),
            rx.cond(
                case.max_gpu_length_mm != None,
                rx.text(
                    "Maximum GPU length: ",
                    case.max_gpu_length_mm,
                    " mm",
                ),
                rx.text("Maximum GPU length: Not specified", color="gray"),
            ),
            rx.cond(
                case.max_cpu_cooler_height_mm != None,
                rx.text(
                    "Maximum CPU cooler height: ",
                    case.max_cpu_cooler_height_mm,
                    " mm",
                ),
                rx.text(
                    "Maximum CPU cooler height: Not specified",
                    color="gray",
                ),
            ),
            spacing="3",
            align="start",
            width="100%",
            min_width="0",
        ),
        size="3",
        width="100%",
        key=case.id,
        style=CATALOG_CARD_STYLE,
    )


def case_page() -> rx.Component:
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
                    "Cases",
                    size=rx.breakpoints(initial="7", md="8"),
                    as_="h1",
                    letter_spacing="-0.03em",
                ),
                rx.text(
                    "Explore cases for your next build.",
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
                        case_filter(
                            "Manufacturer",
                            CaseState.manufacturer_search,
                            CaseState.set_manufacturer_search,
                        ),
                        case_filter(
                            "Model",
                            CaseState.model_search,
                            CaseState.set_model_search,
                        ),
                        case_filter(
                            "Case type",
                            CaseState.case_type_search,
                            CaseState.set_case_type_search,
                            max_length=30,
                        ),
                        case_filter(
                            "Motherboard form factor",
                            CaseState.motherboard_form_factor_search,
                            CaseState.set_motherboard_form_factor_search,
                            max_length=30,
                        ),
                        case_filter(
                            "PSU form factor",
                            CaseState.psu_form_factor_search,
                            CaseState.set_psu_form_factor_search,
                            max_length=30,
                        ),
                        case_filter(
                            "Minimum GPU clearance (mm)",
                            CaseState.min_gpu_length_mm_search,
                            CaseState.set_min_gpu_length_mm_search,
                            type="number",
                            min=1,
                            step=1,
                        ),
                        case_filter(
                            "Minimum CPU cooler clearance (mm)",
                            CaseState.min_cpu_cooler_height_mm_search,
                            CaseState.set_min_cpu_cooler_height_mm_search,
                            type="number",
                            min=1,
                            step=1,
                        ),
                        case_filter(
                            "Minimum price (€)",
                            CaseState.min_price_search,
                            CaseState.set_min_price_search,
                            type="number",
                            min=0,
                            step="0.01",
                        ),
                        case_filter(
                            "Maximum price (€)",
                            CaseState.max_price_search,
                            CaseState.set_max_price_search,
                            type="number",
                            min=0,
                            step="0.01",
                        ),
                        catalog_filter(
                            "Sort",
                            catalog_select(
                                ["Default"] + list(CASE_SORT_OPTIONS),
                                value=CaseState.sort_choice,
                                on_change=CaseState.set_sort_choice,
                                disabled=CaseState.is_loading,
                                label="Sort",
                            ),
                        ),
                        catalog_filter(
                            "Results per page",
                            catalog_select(
                                ["5", "10", "20"],
                                value=CaseState.page_size,
                                on_change=CaseState.set_page_size,
                                disabled=CaseState.is_loading,
                                label="Results per page",
                            ),
                        ),
                        columns=rx.breakpoints(initial="1", sm="2", lg="3"),
                        spacing="4",
                        width="100%",
                    ),
                    rx.checkbox(
                        "In stock only",
                        checked=CaseState.in_stock_only,
                        on_change=CaseState.set_in_stock_only,
                        disabled=CaseState.is_loading,
                    ),
                    rx.flex(
                        rx.button(
                            "Search Cases",
                            on_click=CaseState.load_cases,
                            disabled=CaseState.is_loading,
                            size="3",
                            style=CATALOG_PRIMARY_BUTTON_STYLE,
                        ),
                        rx.button(
                            "Reset filters",
                            on_click=CaseState.reset_filters,
                            disabled=CaseState.is_loading,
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
                CaseState.is_loading,
                rx.text("Loading cases...", role="status"),
                rx.cond(
                    CaseState.error_message != "",
                    rx.text(
                        CaseState.error_message,
                        color="red",
                        role="alert",
                    ),
                    rx.vstack(
                        rx.heading(
                            "Results: ",
                            CaseState.total,
                            size="5",
                            as_="h2",
                        ),
                        rx.cond(
                            CaseState.case_items.length() > 0,
                            rx.grid(
                                rx.foreach(
                                    CaseState.case_items,
                                    case_card,
                                ),
                                columns=rx.breakpoints(
                                    initial="1",
                                    sm="2",
                                    lg="3",
                                ),
                                spacing="4",
                                width="100%",
                            ),
                            rx.text("No cases found."),
                        ),
                        rx.flex(
                            rx.button(
                                "Previous",
                                on_click=CaseState.previous_page,
                                disabled=(
                                    CaseState.is_loading
                                    | (CaseState.previous_offset == None)
                                ),
                                variant="soft",
                                size="3",
                                style=CATALOG_SECONDARY_BUTTON_STYLE,
                            ),
                            rx.text(
                                "Page ",
                                CaseState.page,
                                " of ",
                                CaseState.total_pages,
                            ),
                            rx.button(
                                "Next",
                                on_click=CaseState.next_page,
                                disabled=(
                                    CaseState.is_loading
                                    | (CaseState.next_offset == None)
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