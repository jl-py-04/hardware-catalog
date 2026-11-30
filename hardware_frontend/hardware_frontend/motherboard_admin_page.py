"""Motherboard-specific fields for the shared catalog management page."""

import reflex as rx

from .catalog_admin_fields import catalog_admin_field
from .catalog_admin_models import MAX_INTEGER
from .catalog_admin_page import catalog_admin_page
from .motherboard_admin_state import MotherboardAdminState


def motherboard_admin_page() -> rx.Component:
    return catalog_admin_page(
        MotherboardAdminState,
        catalog_label="Motherboards",
        catalog_path="/motherboards",
        extra_fields=[
            catalog_admin_field(
                MotherboardAdminState, "Socket", "socket", max_length=30,
            ),
            catalog_admin_field(
                MotherboardAdminState, "Chipset", "chipset", max_length=50,
            ),
            catalog_admin_field(
                MotherboardAdminState, "Form factor", "form_factor", max_length=30,
            ),
            catalog_admin_field(
                MotherboardAdminState, "Memory type", "memory_type", max_length=20,
            ),
            catalog_admin_field(
                MotherboardAdminState, "Memory slots", "memory_slots",
                input_type="number", minimum="1", maximum=str(MAX_INTEGER), step="1",
            ),
            catalog_admin_field(
                MotherboardAdminState, "Maximum memory (GB)", "max_memory_gb",
                input_type="number", minimum="1", maximum=str(MAX_INTEGER), step="1",
            ),
        ],
    )