"""RAM-specific configuration for the shared catalog management state."""

from typing import ClassVar

import reflex as rx
from pydantic import BaseModel
from reflex_base.event import EventHandler

from .catalog_admin_models import RAMWriteData
from .catalog_admin_state import CatalogAdminState
from .ram_state import RAMData, RAMState


class RAMAdminState(CatalogAdminState, rx.State):
    RESOURCE: ClassVar[str] = "ram"
    DEFAULT_CATEGORY: ClassVar[str] = "ram"
    ITEM_LABEL: ClassVar[str] = "RAM"
    WRITE_MODEL: ClassVar[type[BaseModel]] = RAMWriteData
    RESPONSE_MODEL: ClassVar[type[BaseModel]] = RAMData
    REFRESH_EVENT: ClassVar[EventHandler] = RAMState.load_ram

    category_input: str = "ram"
    memory_type_input: str = ""
    capacity_gb_input: str = ""
    speed_mts_input: str = ""
    modules_input: str = ""