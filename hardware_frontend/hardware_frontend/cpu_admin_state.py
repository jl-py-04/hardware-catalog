"""CPU-specific configuration for the shared catalog management state."""

from typing import ClassVar

import reflex as rx
from pydantic import BaseModel
from reflex_base.event import EventHandler

from .catalog_admin_models import CPUWriteData
from .catalog_admin_state import CatalogAdminState
from .cpu_state import CPUData, CPUState


class CPUAdminState(CatalogAdminState, rx.State):
    RESOURCE: ClassVar[str] = "cpus"
    DEFAULT_CATEGORY: ClassVar[str] = "cpu"
    ITEM_LABEL: ClassVar[str] = "CPU"
    WRITE_MODEL: ClassVar[type[BaseModel]] = CPUWriteData
    RESPONSE_MODEL: ClassVar[type[BaseModel]] = CPUData
    REFRESH_EVENT: ClassVar[EventHandler] = CPUState.load_cpus

    category_input: str = "cpu"
    socket_input: str = ""
    cores_input: str = ""
    threads_input: str = ""