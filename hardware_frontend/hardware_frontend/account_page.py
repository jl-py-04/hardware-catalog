"""Account forms and the current user's account view."""

import reflex as rx

from .auth_state import AuthState
from .catalog_styles import (
    CATALOG_CARD_STYLE,
    CATALOG_CONTROL_STYLE,
    CATALOG_PRIMARY_BUTTON_STYLE,
    CATALOG_SECONDARY_BUTTON_STYLE,
)


_ACCOUNT_TAB_STYLE = {
    **CATALOG_SECONDARY_BUTTON_STYLE,
    "flex": "1",
    "&[data-state='active']": {
        "background": "#142a46",
        "color": "#ffffff",
    },
    "&[data-state='active']:not(:disabled):hover": {
        "background": "#203c5f",
    },
}


def _auth_form(is_registration: bool) -> rx.Component:
    prefix = "register" if is_registration else "login"

    return rx.form(
        rx.vstack(
            rx.el.label(
                "Username",
                html_for=f"{prefix}-username",
                font_size="0.875rem",
                font_weight="500",
            ),
            rx.input(
                id=f"{prefix}-username",
                name="username",
                type="text",
                min_length=3 if is_registration else 1,
                max_length=30,
                pattern="[A-Za-z0-9_]{3,30}" if is_registration else None,
                required=True,
                disabled=AuthState.is_loading,
                custom_attrs={"autoComplete": "username"},
                width="100%",
                size="3",
                style=CATALOG_CONTROL_STYLE,
            ),
            rx.el.label(
                "Password",
                html_for=f"{prefix}-password",
                font_size="0.875rem",
                font_weight="500",
            ),
            rx.input(
                id=f"{prefix}-password",
                name="password",
                type="password",
                min_length=15 if is_registration else 1,
                max_length=128,
                required=True,
                disabled=AuthState.is_loading,
                custom_attrs={
                    "autoComplete": (
                        "new-password" if is_registration else "current-password"
                    ),
                },
                width="100%",
                size="3",
                style=CATALOG_CONTROL_STYLE,
            ),
            rx.text(
                (
                    "Username: 3-30 letters, digits, or underscores. "
                    "Password: 15-128 characters."
                ) if is_registration else "Use your existing username and password.",
                size="2",
                color="gray",
            ),
            rx.button(
                "Create account" if is_registration else "Log in",
                type="submit",
                loading=AuthState.is_loading,
                disabled=AuthState.is_loading,
                width="100%",
                size="3",
                style=CATALOG_PRIMARY_BUTTON_STYLE,
            ),
            spacing="3",
            align="start",
            width="100%",
        ),
        on_submit=AuthState.register if is_registration else AuthState.login,
        reset_on_submit=True,
        width="100%",
    )


def _delete_account_form() -> rx.Component:
    return rx.form(
        rx.vstack(
            rx.text("Permanently delete your account. This cannot be undone.", size="2"),
            rx.el.label(
                "Current password",
                html_for="current_password",
                font_size="0.875rem",
                font_weight="500",
            ),
            rx.input(
                id="current_password",
                name="current_password",
                type="password",
                min_length=1,
                max_length=128,
                required=True,
                disabled=AuthState.is_loading,
                custom_attrs={"autoComplete": "current-password"},
                width="100%",
                size="3",
                style=CATALOG_CONTROL_STYLE,
            ),
            rx.el.label(
                "Type DELETE to confirm",
                html_for="confirmation",
                font_size="0.875rem",
                font_weight="500",
            ),
            rx.input(
                id="confirmation",
                name="confirmation",
                type="text",
                min_length=6,
                max_length=6,
                pattern="DELETE",
                required=True,
                disabled=AuthState.is_loading,
                custom_attrs={"autoComplete": "off"},
                width="100%",
                size="3",
                style=CATALOG_CONTROL_STYLE,
            ),
            rx.button(
                "Delete my account",
                type="submit",
                color_scheme="red",
                loading=AuthState.is_loading,
                disabled=AuthState.is_loading,
                width="100%",
                size="3",
                style={
                    **CATALOG_PRIMARY_BUTTON_STYLE,
                    "background": "#8f232c",
                    "border": "1px solid #b43b47",
                    "&:not(:disabled):hover": {"background": "#a62b37"},
                },
            ),
            spacing="3",
            align="start",
            width="100%",
        ),
        on_submit=AuthState.delete_account,
        reset_on_submit=True,
        width="100%",
    )


def _account_deletion_section() -> rx.Component:
    return rx.vstack(
        rx.heading("Delete your account", size="4", as_="h3"),
        rx.cond(
            AuthState.can_delete_account,
            _delete_account_form(),
            rx.text(AuthState.account_deletion_block_reason, size="2", color="gray"),
        ),
        border_top="1px solid #243f60",
        padding_top="1.5rem",
        spacing="3",
        align="start",
        width="100%",
    )


def _admin_link(label: str, path: str) -> rx.Component:
    return rx.link(
        label,
        href=path,
        display="flex",
        align_items="center",
        width="100%",
        style=CATALOG_SECONDARY_BUTTON_STYLE,
    )


def account_page() -> rx.Component:
    return rx.container(
        rx.color_mode.button(position="top-right"),
        rx.vstack(
            rx.box(
                rx.link(
                    "Back to categories",
                    href="/",
                    display="inline-flex",
                    align_items="center",
                    style=CATALOG_SECONDARY_BUTTON_STYLE,
                ),
                min_height="4rem",
                padding_right="4rem",
                width="100%",
            ),
            rx.heading("Account", size={"initial": "7", "md": "8"}, as_="h1"),
            rx.text(
                "Your account for the hardware catalog.",
                size={"initial": "4", "sm": "5"},
                color=rx.color("gray", 11),
                line_height="1.7",
            ),
            rx.cond(
                AuthState.error_message != "",
                rx.callout(
                    AuthState.error_message,
                    icon="triangle-alert",
                    color_scheme="red",
                    role="alert",
                    width="100%",
                ),
            ),
            rx.cond(
                AuthState.success_message != "",
                rx.callout(
                    AuthState.success_message,
                    icon="circle-check",
                    color_scheme="green",
                    role="status",
                    width="100%",
                ),
            ),
            rx.cond(
                AuthState.is_authenticated,
                rx.card(
                    rx.vstack(
                        rx.heading("Your account", size="5", as_="h2"),
                        rx.text("Signed in as: ", AuthState.username),
                        rx.badge(
                            rx.cond(AuthState.is_admin, "Administrator", "Member"),
                            color_scheme="gray",
                            variant="surface",
                            size="2",
                        ),
                        rx.cond(
                            AuthState.is_admin,
                            rx.vstack(
                                rx.heading("Catalogue management", size="4", as_="h3"),
                                rx.grid(
                                    _admin_link("Manage CPUs", "/admin/cpus"),
                                    _admin_link("Manage GPUs", "/admin/gpus"),
                                    _admin_link("Manage Motherboards", "/admin/motherboards"),
                                    _admin_link("Manage RAM", "/admin/ram"),
                                    _admin_link("Manage Storage", "/admin/storage"),
                                    _admin_link("Manage Power Supplies", "/admin/power-supplies"),
                                    _admin_link("Manage Cases", "/admin/cases"),
                                    _admin_link("Manage CPU Coolers", "/admin/cpu-coolers"),
                                    _admin_link("Manage Case Fans", "/admin/case-fans"),
                                    columns={"initial": "1", "sm": "2"},
                                    spacing="3",
                                    width="100%",
                                ),
                                spacing="3",
                                align="start",
                                width="100%",
                            ),
                        ),
                        rx.button(
                            "Log out",
                            on_click=AuthState.logout,
                            disabled=AuthState.is_loading,
                            width="100%",
                            size="3",
                            style=CATALOG_SECONDARY_BUTTON_STYLE,
                        ),
                        _account_deletion_section(),
                        spacing="4",
                        align="start",
                        width="100%",
                    ),
                    size="3",
                    width="100%",
                    style=CATALOG_CARD_STYLE,
                ),
                rx.card(
                    rx.tabs.root(
                        rx.tabs.list(
                            rx.tabs.trigger(
                                "Log in",
                                value="login",
                                disabled=AuthState.is_loading,
                                style=_ACCOUNT_TAB_STYLE,
                            ),
                            rx.tabs.trigger(
                                "Register",
                                value="register",
                                disabled=AuthState.is_loading,
                                style=_ACCOUNT_TAB_STYLE,
                            ),
                            size="2",
                            gap="0.5rem",
                            width="100%",
                        ),
                        rx.tabs.content(
                            _auth_form(False), value="login", padding_top="1.5rem",
                        ),
                        rx.tabs.content(
                            _auth_form(True), value="register", padding_top="1.5rem",
                        ),
                        default_value="login",
                        width="100%",
                    ),
                    size="3",
                    width="100%",
                    style=CATALOG_CARD_STYLE,
                ),
            ),
            spacing="5",
            align="start",
            width="100%",
        ),
        size="2",
        padding_top="2rem",
        padding_bottom="4rem",
    )