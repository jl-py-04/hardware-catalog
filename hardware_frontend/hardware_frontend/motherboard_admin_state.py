"""Motherboard-specific configuration for the shared catalog management state."""

from typing import ClassVar

import reflex as rx
from pydantic import BaseModel
from reflex_base.event import EventHandler

from .catalog_admin_models import MotherboardWriteData
from .catalog_admin_state import CatalogAdminState
from .motherboard_state import MotherboardData, MotherboardState


class MotherboardAdminState(CatalogAdminState, rx.State):
    RESOURCE: ClassVar[str] = "motherboards"
    DEFAULT_CATEGORY: ClassVar[str] = "motherboard"
    ITEM_LABEL: ClassVar[str] = "Motherboard"
    WRITE_MODEL: ClassVar[type[BaseModel]] = MotherboardWriteData
    RESPONSE_MODEL: ClassVar[type[BaseModel]] = MotherboardData
    REFRESH_EVENT: ClassVar[EventHandler] = MotherboardState.load_motherboards

    category_input: str = "motherboard"
    socket_input: str = ""
    chipset_input: str = ""
    form_factor_input: str = ""
    memory_type_input: str = ""
    memory_slots_input: str = ""
    max_memory_gb_input: str = ""