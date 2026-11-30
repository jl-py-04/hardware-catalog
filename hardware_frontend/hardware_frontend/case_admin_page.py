"""Case-specific fields for the shared catalog management page."""

import reflex as rx

from .catalog_admin_fields import catalog_admin_field
from .catalog_admin_list_fields import catalog_admin_list_field
from .catalog_admin_models import MAX_INTEGER
from .catalog_admin_page import catalog_admin_page
from .case_admin_state import CaseAdminState


def case_admin_page() -> rx.Component:
    return catalog_admin_page(
        CaseAdminState,
        catalog_label="Cases",
        catalog_path="/cases",
        extra_fields=[
            catalog_admin_field(
                CaseAdminState, "Case type", "case_type", max_length=30,
            ),
            catalog_admin_list_field(
                CaseAdminState, "Motherboard form factors", "motherboard_form_factors",
                CaseAdminState.motherboard_form_factor_items,
            ),
            catalog_admin_list_field(
                CaseAdminState, "PSU form factors", "psu_form_factors",
                CaseAdminState.psu_form_factor_items,
            ),
            catalog_admin_field(
                CaseAdminState, "Maximum GPU length (mm)", "max_gpu_length_mm",
                input_type="number", required=False,
                minimum="1", maximum=str(MAX_INTEGER), step="1",
            ),
            catalog_admin_field(
                CaseAdminState, "Maximum CPU cooler height (mm)", "max_cpu_cooler_height_mm",
                input_type="number", required=False,
                minimum="1", maximum=str(MAX_INTEGER), step="1",
            ),
        ],
    )