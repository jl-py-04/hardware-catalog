"""CPU-cooler-specific fields for the shared catalog management page."""

import reflex as rx

from .catalog_admin_fields import catalog_admin_field
from .catalog_admin_list_fields import catalog_admin_list_field
from .catalog_admin_models import MAX_INTEGER
from .catalog_admin_page import catalog_admin_page
from .cpu_cooler_admin_state import CPUCoolerAdminState


def cpu_cooler_admin_page() -> rx.Component:
    return catalog_admin_page(
        CPUCoolerAdminState,
        catalog_label="CPU Coolers",
        catalog_path="/cpu-coolers",
        extra_fields=[
            catalog_admin_field(
                CPUCoolerAdminState, "Cooler type (Air or AIO)", "cooler_type", max_length=10,
            ),
            catalog_admin_list_field(
                CPUCoolerAdminState, "Supported sockets", "supported_sockets",
                CPUCoolerAdminState.supported_socket_items,
                item_label="socket",
            ),
            catalog_admin_field(
                CPUCoolerAdminState, "Height (mm)", "height_mm", input_type="number",
                required=False, minimum="1", maximum=str(MAX_INTEGER), step="1",
            ),
            catalog_admin_field(
                CPUCoolerAdminState, "Radiator size (mm)", "radiator_size_mm", input_type="number",
                required=False, minimum="1", maximum=str(MAX_INTEGER), step="1",
            ),
            rx.text(
                "Air coolers use height; AIO coolers use radiator size. Both fields are optional. "
                "When changing type, clear the measurement that no longer applies.",
                size="2", color="gray",
            ),
        ],
    )