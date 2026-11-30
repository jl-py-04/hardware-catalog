"""Shared visual styles for public catalogue components."""

import reflex as rx


CATALOG_CARD_STYLE = {
    "background": rx.color_mode_cond(light="#ffffff", dark="#181818"),
    "border": "1px solid #243f60",
    "border_radius": "1rem",
    "height": "100%",
    "min_width": "0",
    "overflow_wrap": "anywhere",
}

CATALOG_CONTROL_STYLE = {
    "background": rx.color_mode_cond(light="#ffffff", dark="#111214"),
    "color": rx.color("gray", 12),
    "border": "1px solid #243f60",
    "border_radius": "0.65rem",
    "box_shadow": "none",
    "min_height": "2.75rem",
    "min_width": "0",
    "_focus_within": {
        "outline": "2px solid #476f9c",
        "outline_offset": "2px",
        "box_shadow": "none",
    },
    "_disabled": {"opacity": "0.55"},
    "&:has(input:disabled)": {"opacity": "0.55"},
}

_BUTTON_STYLE = {
    "border": "1px solid #243f60",
    "border_radius": "0.65rem",
    "min_height": "2.75rem",
    "padding": "0.6rem 1rem",
    "_focus_visible": {
        "outline": "2px solid #476f9c",
        "outline_offset": "3px",
    },
    "_disabled": {"opacity": "0.55", "cursor": "not-allowed"},
}

CATALOG_PRIMARY_BUTTON_STYLE = {
    **_BUTTON_STYLE,
    "background": "#142a46",
    "color": "#ffffff",
    "&:not(:disabled):hover": {"background": "#203c5f"},
}

CATALOG_SECONDARY_BUTTON_STYLE = {
    **_BUTTON_STYLE,
    "background": rx.color_mode_cond(light="#ffffff", dark="#181818"),
    "color": rx.color("gray", 12),
    "&:not(:disabled):hover": {
        "background": rx.color_mode_cond(light="#eef2f7", dark="#202a37"),
    },
}