"""GPU-specific fields for the shared catalog management page."""

import reflex as rx

from .catalog_admin_fields import catalog_admin_field
from .catalog_admin_models import MAX_INTEGER
from .catalog_admin_page import catalog_admin_page
from .gpu_admin_state import GPUAdminState


def gpu_admin_page() -> rx.Component:
    return catalog_admin_page(
        GPUAdminState,
        catalog_label="GPUs",
        catalog_path="/gpus",
        extra_fields=[
            catalog_admin_field(
                GPUAdminState, "VRAM (GB)", "vram_gb", input_type="number",
                required=False, minimum="1", maximum=str(MAX_INTEGER), step="1",
            ),
            catalog_admin_field(
                GPUAdminState, "Power (W)", "power_watts", input_type="number",
                required=False, minimum="1", maximum=str(MAX_INTEGER), step="1",
            ),
        ],
    )