"""Public power supply catalogue page, filters, and result cards."""

import reflex as rx

from .auth_state import AuthState
from .power_supply_state import (
    POWER_SUPPLY_SORT_OPTIONS,
    PowerSupplyData,
    PowerSupplyState,
)
from .catalog_components import catalog_filter, catalog_input, catalog_select
from .catalog_styles import (
    CATALOG_CARD_STYLE,
    CATALOG_PRIMARY_BUTTON_STYLE,
    CATALOG_SECONDARY_BUTTON_STYLE,
)


def power_supply_filter(
    label: str,
    value: rx.Var[str],
    on_change: rx.EventHandler,
    **input_props,
) -> rx.Component:
    return catalog_input(
        label,
        value,
        on_change,
        disabled=PowerSupplyState.is_loading,
        **input_props,
    )


def power_supply_card(
    power_supply: rx.Var[PowerSupplyData],
) -> rx.Component:
    return rx.card(
        rx.vstack(
            rx.cond(
                AuthState.is_admin,
                rx.text("Power supply ID: ", power_supply.id, size="2", color="gray"),
            ),
            rx.text(
                power_supply.manufacturer,
                size="3",
                color="gray",
            ),
            rx.heading(
                power_supply.model,
                size="5",
                as_="h3",
            ),
            rx.cond(
                power_supply.price != None,
                rx.text(
                    "Price: €",
                    power_supply.price,
                    size="5",
                    weight="bold",
                ),
                rx.text("Price unavailable", color="gray"),
            ),
            rx.cond(
                power_supply.stock == None,
                rx.text("Stock unknown", color="gray"),
                rx.cond(
                    power_supply.stock == 0,
                    rx.text("Out of stock", color="red"),
                    rx.text(
                        "In stock: ",
                        power_supply.stock,
                        color="green",
                    ),
                ),
            ),
            rx.text("Wattage: ", power_supply.wattage, " W"),
            rx.text("Form factor: ", power_supply.form_factor),
            rx.cond(
                power_supply.efficiency_rating != None,
                rx.text(
                    "Efficiency rating: ",
                    power_supply.efficiency_rating,
                ),
                rx.text("Efficiency rating: Not specified", color="gray"),
            ),
            rx.text("Modularity: ", power_supply.modularity),
            spacing="3",
            align="start",
            width="100%",
            min_width="0",
        ),
        size="3",
        width="100%",
        key=power_supply.id,
        style=CATALOG_CARD_STYLE,
    )


def power_supply_page() -> rx.Component:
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
                    "Power Supplies",
                    size=rx.breakpoints(initial="7", md="8"),
                    as_="h1",
                    letter_spacing="-0.03em",
                ),
                rx.text(
                    "Explore power supplies for your next build.",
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
                        power_supply_filter(
                            "Manufacturer",
                            PowerSupplyState.manufacturer_search,
                            PowerSupplyState.set_manufacturer_search,
                        ),
                        power_supply_filter(
                            "Model",
                            PowerSupplyState.model_search,
                            PowerSupplyState.set_model_search,
                        ),
                        power_supply_filter(
                            "Form factor",
                            PowerSupplyState.form_factor_search,
                            PowerSupplyState.set_form_factor_search,
                            max_length=30,
                        ),
                        power_supply_filter(
                            "Efficiency rating",
                            PowerSupplyState.efficiency_rating_search,
                            PowerSupplyState.set_efficiency_rating_search,
                            max_length=50,
                        ),
                        power_supply_filter(
                            "Modularity",
                            PowerSupplyState.modularity_search,
                            PowerSupplyState.set_modularity_search,
                            max_length=20,
                        ),
                        power_supply_filter(
                            "Minimum wattage (W)",
                            PowerSupplyState.min_wattage_search,
                            PowerSupplyState.set_min_wattage_search,
                            type="number",
                            min=1,
                            step=1,
                        ),
                        power_supply_filter(
                            "Maximum wattage (W)",
                            PowerSupplyState.max_wattage_search,
                            PowerSupplyState.set_max_wattage_search,
                            type="number",
                            min=1,
                            step=1,
                        ),
                        power_supply_filter(
                            "Minimum price (€)",
                            PowerSupplyState.min_price_search,
                            PowerSupplyState.set_min_price_search,
                            type="number",
                            min=0,
                            step="0.01",
                        ),
                        power_supply_filter(
                            "Maximum price (€)",
                            PowerSupplyState.max_price_search,
                            PowerSupplyState.set_max_price_search,
                            type="number",
                            min=0,
                            step="0.01",
                        ),
                        catalog_filter(
                            "Sort",
                            catalog_select(
                                ["Default"] + list(POWER_SUPPLY_SORT_OPTIONS),
                                value=PowerSupplyState.sort_choice,
                                on_change=PowerSupplyState.set_sort_choice,
                                disabled=PowerSupplyState.is_loading,
                                label="Sort",
                            ),
                        ),
                        catalog_filter(
                            "Results per page",
                            catalog_select(
                                ["5", "10", "20"],
                                value=PowerSupplyState.page_size,
                                on_change=PowerSupplyState.set_page_size,
                                disabled=PowerSupplyState.is_loading,
                                label="Results per page",
                            ),
                        ),
                        columns=rx.breakpoints(initial="1", sm="2", lg="3"),
                        spacing="4",
                        width="100%",
                    ),
                    rx.checkbox(
                        "In stock only",
                        checked=PowerSupplyState.in_stock_only,
                        on_change=PowerSupplyState.set_in_stock_only,
                        disabled=PowerSupplyState.is_loading,
                    ),
                    rx.flex(
                        rx.button(
                            "Search Power Supplies",
                            on_click=PowerSupplyState.load_power_supplies,
                            disabled=PowerSupplyState.is_loading,
                            size="3",
                            style=CATALOG_PRIMARY_BUTTON_STYLE,
                        ),
                        rx.button(
                            "Reset filters",
                            on_click=PowerSupplyState.reset_filters,
                            disabled=PowerSupplyState.is_loading,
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
                PowerSupplyState.is_loading,
                rx.text("Loading power supplies...", role="status"),
                rx.cond(
                    PowerSupplyState.error_message != "",
                    rx.text(
                        PowerSupplyState.error_message,
                        color="red",
                        role="alert",
                    ),
                    rx.vstack(
                        rx.heading(
                            "Results: ",
                            PowerSupplyState.total,
                            size="5",
                            as_="h2",
                        ),
                        rx.cond(
                            PowerSupplyState.power_supply_items.length() > 0,
                            rx.grid(
                                rx.foreach(
                                    PowerSupplyState.power_supply_items,
                                    power_supply_card,
                                ),
                                columns=rx.breakpoints(
                                    initial="1",
                                    sm="2",
                                    lg="3",
                                ),
                                spacing="4",
                                width="100%",
                            ),
                            rx.text("No power supplies found."),
                        ),
                        rx.flex(
                            rx.button(
                                "Previous",
                                on_click=PowerSupplyState.previous_page,
                                disabled=(
                                    PowerSupplyState.is_loading
                                    | (PowerSupplyState.previous_offset == None)
                                ),
                                variant="soft",
                                size="3",
                                style=CATALOG_SECONDARY_BUTTON_STYLE,
                            ),
                            rx.text(
                                "Page ",
                                PowerSupplyState.page,
                                " of ",
                                PowerSupplyState.total_pages,
                            ),
                            rx.button(
                                "Next",
                                on_click=PowerSupplyState.next_page,
                                disabled=(
                                    PowerSupplyState.is_loading
                                    | (PowerSupplyState.next_offset == None)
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