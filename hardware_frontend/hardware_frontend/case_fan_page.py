"""Public case fan catalogue page, filters, and result cards."""

import reflex as rx

from .auth_state import AuthState
from .case_fan_state import (
    CASE_FAN_SORT_OPTIONS,
    CaseFanData,
    CaseFanState,
)
from .catalog_components import catalog_filter, catalog_input, catalog_select
from .catalog_styles import (
    CATALOG_CARD_STYLE,
    CATALOG_PRIMARY_BUTTON_STYLE,
    CATALOG_SECONDARY_BUTTON_STYLE,
)


def case_fan_filter(
    label: str,
    value: rx.Var[str],
    on_change: rx.EventHandler,
    **input_props,
) -> rx.Component:
    return catalog_input(
        label,
        value,
        on_change,
        disabled=CaseFanState.is_loading,
        **input_props,
    )


def case_fan_card(case_fan: rx.Var[CaseFanData]) -> rx.Component:
    return rx.card(
        rx.vstack(
            rx.cond(
                AuthState.is_admin,
                rx.text("Case fan ID: ", case_fan.id, size="2", color="gray"),
            ),
            rx.text(
                case_fan.manufacturer,
                size="3",
                color="gray",
            ),
            rx.heading(
                case_fan.model,
                size="5",
                as_="h3",
            ),
            rx.cond(
                case_fan.price != None,
                rx.text(
                    "Price: €",
                    case_fan.price,
                    size="5",
                    weight="bold",
                ),
                rx.text("Price unavailable", color="gray"),
            ),
            rx.cond(
                case_fan.stock == None,
                rx.text("Stock unknown", color="gray"),
                rx.cond(
                    case_fan.stock == 0,
                    rx.text("Out of stock", color="red"),
                    rx.text(
                        "In stock: ",
                        case_fan.stock,
                        color="green",
                    ),
                ),
            ),
            rx.text("Fan size: ", case_fan.size_mm, " mm"),
            rx.text("Maximum speed: ", case_fan.max_rpm, " RPM"),
            rx.text(
                "PWM control: ",
                rx.cond(case_fan.pwm, "Yes", "No"),
            ),
            spacing="3",
            align="start",
            width="100%",
            min_width="0",
        ),
        size="3",
        width="100%",
        key=case_fan.id,
        style=CATALOG_CARD_STYLE,
    )


def case_fan_page() -> rx.Component:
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
                    "Case Fans",
                    size=rx.breakpoints(initial="7", md="8"),
                    as_="h1",
                    letter_spacing="-0.03em",
                ),
                rx.text(
                    "Explore case fans for your next build.",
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
                        case_fan_filter(
                            "Manufacturer",
                            CaseFanState.manufacturer_search,
                            CaseFanState.set_manufacturer_search,
                        ),
                        case_fan_filter(
                            "Model",
                            CaseFanState.model_search,
                            CaseFanState.set_model_search,
                        ),
                        case_fan_filter(
                            "Fan size (mm, exact)",
                            CaseFanState.size_mm_search,
                            CaseFanState.set_size_mm_search,
                            type="number",
                            min=1,
                            step=1,
                        ),
                        catalog_filter(
                            "PWM control",
                            catalog_select(
                                ["All", "Yes", "No"],
                                value=CaseFanState.pwm_search,
                                on_change=CaseFanState.set_pwm_search,
                                disabled=CaseFanState.is_loading,
                                label="PWM control",
                            ),
                        ),
                        case_fan_filter(
                            "Minimum rated speed (RPM)",
                            CaseFanState.min_rpm_search,
                            CaseFanState.set_min_rpm_search,
                            type="number",
                            min=1,
                            step=1,
                        ),
                        case_fan_filter(
                            "Maximum rated speed (RPM)",
                            CaseFanState.max_rpm_search,
                            CaseFanState.set_max_rpm_search,
                            type="number",
                            min=1,
                            step=1,
                        ),
                        case_fan_filter(
                            "Minimum price (€)",
                            CaseFanState.min_price_search,
                            CaseFanState.set_min_price_search,
                            type="number",
                            min=0,
                            step="0.01",
                        ),
                        case_fan_filter(
                            "Maximum price (€)",
                            CaseFanState.max_price_search,
                            CaseFanState.set_max_price_search,
                            type="number",
                            min=0,
                            step="0.01",
                        ),
                        catalog_filter(
                            "Sort",
                            catalog_select(
                                ["Default"] + list(CASE_FAN_SORT_OPTIONS),
                                value=CaseFanState.sort_choice,
                                on_change=CaseFanState.set_sort_choice,
                                disabled=CaseFanState.is_loading,
                                label="Sort",
                            ),
                        ),
                        catalog_filter(
                            "Results per page",
                            catalog_select(
                                ["5", "10", "20"],
                                value=CaseFanState.page_size,
                                on_change=CaseFanState.set_page_size,
                                disabled=CaseFanState.is_loading,
                                label="Results per page",
                            ),
                        ),
                        columns=rx.breakpoints(initial="1", sm="2", lg="3"),
                        spacing="4",
                        width="100%",
                    ),
                    rx.text(
                        "RPM filters apply to each fan's rated maximum speed.",
                        color="gray",
                    ),
                    rx.checkbox(
                        "In stock only",
                        checked=CaseFanState.in_stock_only,
                        on_change=CaseFanState.set_in_stock_only,
                        disabled=CaseFanState.is_loading,
                    ),
                    rx.flex(
                        rx.button(
                            "Search Case Fans",
                            on_click=CaseFanState.load_case_fans,
                            disabled=CaseFanState.is_loading,
                            size="3",
                            style=CATALOG_PRIMARY_BUTTON_STYLE,
                        ),
                        rx.button(
                            "Reset filters",
                            on_click=CaseFanState.reset_filters,
                            disabled=CaseFanState.is_loading,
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
                CaseFanState.is_loading,
                rx.text("Loading case fans...", role="status"),
                rx.cond(
                    CaseFanState.error_message != "",
                    rx.text(
                        CaseFanState.error_message,
                        color="red",
                        role="alert",
                    ),
                    rx.vstack(
                        rx.heading(
                            "Results: ",
                            CaseFanState.total,
                            size="5",
                            as_="h2",
                        ),
                        rx.cond(
                            CaseFanState.case_fans.length() > 0,
                            rx.grid(
                                rx.foreach(
                                    CaseFanState.case_fans,
                                    case_fan_card,
                                ),
                                columns=rx.breakpoints(
                                    initial="1",
                                    sm="2",
                                    lg="3",
                                ),
                                spacing="4",
                                width="100%",
                            ),
                            rx.text("No case fans found."),
                        ),
                        rx.flex(
                            rx.button(
                                "Previous",
                                on_click=CaseFanState.previous_page,
                                disabled=(
                                    CaseFanState.is_loading
                                    | (CaseFanState.previous_offset == None)
                                ),
                                variant="soft",
                                size="3",
                                style=CATALOG_SECONDARY_BUTTON_STYLE,
                            ),
                            rx.text(
                                "Page ",
                                CaseFanState.page,
                                " of ",
                                CaseFanState.total_pages,
                            ),
                            rx.button(
                                "Next",
                                on_click=CaseFanState.next_page,
                                disabled=(
                                    CaseFanState.is_loading
                                    | (CaseFanState.next_offset == None)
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