"""Storage-specific configuration for the shared catalog management state."""

from typing import ClassVar

import reflex as rx
from pydantic import BaseModel
from reflex_base.event import EventHandler

from .catalog_admin_models import StorageWriteData
from .catalog_admin_state import CatalogAdminState
from .storage_state import StorageData, StorageState


class StorageAdminState(CatalogAdminState, rx.State):
    RESOURCE: ClassVar[str] = "storage"
    DEFAULT_CATEGORY: ClassVar[str] = "storage"
    ITEM_LABEL: ClassVar[str] = "Storage"
    WRITE_MODEL: ClassVar[type[BaseModel]] = StorageWriteData
    RESPONSE_MODEL: ClassVar[type[BaseModel]] = StorageData
    REFRESH_EVENT: ClassVar[EventHandler] = StorageState.load_storage

    category_input: str = "storage"
    storage_type_input: str = ""
    capacity_gb_input: str = ""
    interface_input: str = ""
    form_factor_input: str = ""
    read_speed_mbps_input: str = ""
    write_speed_mbps_input: str = ""