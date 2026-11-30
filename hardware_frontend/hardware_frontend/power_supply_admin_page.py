"""Power-supply-specific fields for the shared catalog management page."""

import reflex as rx

from .catalog_admin_fields import catalog_admin_field
from .catalog_admin_models import MAX_INTEGER
from .catalog_admin_page import catalog_admin_page
from .power_supply_admin_state import PowerSupplyAdminState


def power_supply_admin_page() -> rx.Component:
    return catalog_admin_page(
        PowerSupplyAdminState,
        catalog_label="Power supplies",
        catalog_path="/power-supplies",
        extra_fields=[
            catalog_admin_field(
                PowerSupplyAdminState, "Wattage (W)", "wattage",
                input_type="number", minimum="1", maximum=str(MAX_INTEGER), step="1",
            ),
            catalog_admin_field(
                PowerSupplyAdminState, "Form factor", "form_factor", max_length=30,
            ),
            catalog_admin_field(
                PowerSupplyAdminState, "Efficiency rating", "efficiency_rating",
                required=False, max_length=50,
            ),
            catalog_admin_field(
                PowerSupplyAdminState,
                "Modularity (non-modular, semi-modular or fully modular)",
                "modularity", max_length=20,
            ),
        ],
    )