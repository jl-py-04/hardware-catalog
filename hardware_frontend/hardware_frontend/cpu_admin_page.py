"""CPU-specific fields for the shared catalog management page."""

import reflex as rx

from .catalog_admin_fields import catalog_admin_field
from .catalog_admin_models import MAX_INTEGER
from .catalog_admin_page import catalog_admin_page
from .cpu_admin_state import CPUAdminState


def cpu_admin_page() -> rx.Component:
    return catalog_admin_page(
        CPUAdminState,
        catalog_label="CPUs",
        catalog_path="/cpus",
        extra_fields=[
            catalog_admin_field(
                CPUAdminState, "Socket", "socket",
                required=False, max_length=30,
            ),
            catalog_admin_field(
                CPUAdminState, "Cores", "cores", input_type="number",
                required=False, minimum="1", maximum=str(MAX_INTEGER), step="1",
            ),
            catalog_admin_field(
                CPUAdminState, "Threads", "threads", input_type="number",
                required=False, minimum="1", maximum=str(MAX_INTEGER), step="1",
            ),
        ],
    )