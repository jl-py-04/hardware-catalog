"""Reusable filter controls for public catalogue pages."""

import reflex as rx

from .catalog_styles import CATALOG_CONTROL_STYLE


def catalog_filter(label: str, control: rx.Component) -> rx.Component:
    return rx.vstack(
        rx.text(label, size="2", weight="medium"),
        control,
        spacing="2",
        align="start",
        width="100%",
        min_width="0",
    )


def catalog_input(
    label: str,
    value: rx.Var[str],
    on_change: rx.EventHandler,
    *,
    disabled: rx.Var[bool],
    placeholder: str = "Enter value...",
    aria_label: str | None = None,
    **input_props,
) -> rx.Component:
    return catalog_filter(
        label,
        rx.input(
            placeholder=placeholder,
            aria_label=label if aria_label is None else aria_label,
            value=value,
            on_change=on_change,
            disabled=disabled,
            width="100%",
            size="3",
            style=CATALOG_CONTROL_STYLE,
            **input_props,
        ),
    )


def catalog_select(
    options: list[str],
    *,
    label: str,
    value: rx.Var[str],
    on_change: rx.EventHandler,
    disabled: rx.Var[bool],
) -> rx.Component:
    return rx.select.root(
        rx.select.trigger(
            aria_label=label,
            width="100%",
            style=CATALOG_CONTROL_STYLE,
        ),
        rx.select.content(
            rx.select.group(
                *(rx.select.item(option, value=option) for option in options),
            ),
        ),
        value=value,
        on_change=on_change,
        disabled=disabled,
        size="3",
    )