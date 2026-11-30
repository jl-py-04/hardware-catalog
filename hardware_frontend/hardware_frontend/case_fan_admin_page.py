"""Case-fan-specific fields for the shared catalog management page."""

import reflex as rx

from .catalog_admin_fields import catalog_admin_field
from .catalog_admin_models import MAX_INTEGER
from .catalog_admin_page import catalog_admin_page
from .case_fan_admin_state import CaseFanAdminState
from .catalog_styles import CATALOG_CONTROL_STYLE


def _pwm_field() -> rx.Component:
    input_id = "case-fans-admin-pwm"
    return rx.vstack(
        rx.el.label(
            "PWM control", html_for=input_id,
            font_size="0.875rem", font_weight="500",
        ),
        rx.select.root(
            rx.select.trigger(
                id=input_id, placeholder="Select Yes or No", width="100%",
                style=CATALOG_CONTROL_STYLE,
            ),
            rx.select.content(
                rx.select.item("Yes", value="True"),
                rx.select.item("No", value="False"),
            ),
            name="pwm",
            value=CaseFanAdminState.pwm_input,
            on_change=lambda value: CaseFanAdminState.set_input("pwm", value),
            required=True,
            disabled=CaseFanAdminState.is_loading,
            size="3",
        ),
        rx.cond(
            CaseFanAdminState.pwm_input == "",
            rx.text(
                "Choose Yes or No before saving.",
                size="2", color="red", role="alert",
            ),
        ),
        spacing="2", align="start", width="100%", min_width="0",
    )


def case_fan_admin_page() -> rx.Component:
    return catalog_admin_page(
        CaseFanAdminState,
        catalog_label="Case Fans",
        catalog_path="/case-fans",
        extra_fields=[
            catalog_admin_field(
                CaseFanAdminState, "Size (mm)", "size_mm", input_type="number",
                minimum="1", maximum=str(MAX_INTEGER), step="1",
            ),
            catalog_admin_field(
                CaseFanAdminState, "Maximum speed (RPM)", "max_rpm", input_type="number",
                minimum="1", maximum=str(MAX_INTEGER), step="1",
            ),
            _pwm_field(),
        ],
    )