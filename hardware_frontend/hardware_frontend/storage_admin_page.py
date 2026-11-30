"""Storage-specific fields for the shared catalog management page."""

import reflex as rx

from .catalog_admin_fields import catalog_admin_field
from .catalog_admin_models import MAX_INTEGER
from .catalog_admin_page import catalog_admin_page
from .storage_admin_state import StorageAdminState


def storage_admin_page() -> rx.Component:
    return catalog_admin_page(
        StorageAdminState,
        catalog_label="Storage",
        catalog_path="/storage",
        extra_fields=[
            catalog_admin_field(
                StorageAdminState, "Storage type (SSD or HDD)", "storage_type", max_length=10,
            ),
            catalog_admin_field(
                StorageAdminState, "Capacity (GB)", "capacity_gb",
                input_type="number", minimum="1", maximum=str(MAX_INTEGER), step="1",
            ),
            catalog_admin_field(
                StorageAdminState, "Interface", "interface", max_length=30,
            ),
            catalog_admin_field(
                StorageAdminState, "Form factor", "form_factor", max_length=30,
            ),
            catalog_admin_field(
                StorageAdminState, "Read speed (MB/s)", "read_speed_mbps", input_type="number",
                required=False, minimum="1", maximum=str(MAX_INTEGER), step="1",
            ),
            catalog_admin_field(
                StorageAdminState, "Write speed (MB/s)", "write_speed_mbps", input_type="number",
                required=False, minimum="1", maximum=str(MAX_INTEGER), step="1",
            ),
        ],
    )