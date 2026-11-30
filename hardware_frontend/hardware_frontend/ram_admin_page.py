"""RAM-specific fields for the shared catalog management page."""

import reflex as rx

from .catalog_admin_fields import catalog_admin_field
from .catalog_admin_models import MAX_INTEGER
from .catalog_admin_page import catalog_admin_page
from .ram_admin_state import RAMAdminState


def ram_admin_page() -> rx.Component:
    return catalog_admin_page(
        RAMAdminState,
        catalog_label="RAM",
        catalog_path="/ram",
        extra_fields=[
            catalog_admin_field(
                RAMAdminState, "Memory type", "memory_type", max_length=20,
            ),
            catalog_admin_field(
                RAMAdminState, "Capacity (GB)", "capacity_gb",
                input_type="number", minimum="1", maximum=str(MAX_INTEGER), step="1",
            ),
            catalog_admin_field(
                RAMAdminState, "Speed (MT/s)", "speed_mts",
                input_type="number", minimum="1", maximum=str(MAX_INTEGER), step="1",
            ),
            catalog_admin_field(
                RAMAdminState, "Modules", "modules",
                input_type="number", minimum="1", maximum=str(MAX_INTEGER), step="1",
            ),
        ],
    )