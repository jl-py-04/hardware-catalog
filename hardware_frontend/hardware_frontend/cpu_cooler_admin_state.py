"""CPU-cooler configuration for the shared catalog list-management state."""

from typing import ClassVar

import reflex as rx
from pydantic import BaseModel
from reflex_base.event import EventHandler

from .catalog_admin_models import CPUCoolerWriteData
from .catalog_admin_list_state import CatalogListAdminState
from .cpu_cooler_state import CPUCoolerData, CPUCoolerState


class CPUCoolerAdminState(CatalogListAdminState, rx.State):
    RESOURCE: ClassVar[str] = "cpu-coolers"
    DEFAULT_CATEGORY: ClassVar[str] = "cpu_cooler"
    ITEM_LABEL: ClassVar[str] = "CPU cooler"
    WRITE_MODEL: ClassVar[type[BaseModel]] = CPUCoolerWriteData
    RESPONSE_MODEL: ClassVar[type[BaseModel]] = CPUCoolerData
    REFRESH_EVENT: ClassVar[EventHandler] = CPUCoolerState.load_cpu_coolers
    LIST_FIELDS: ClassVar[tuple[str, ...]] = ("supported_sockets",)

    category_input: str = "cpu_cooler"
    cooler_type_input: str = ""
    supported_sockets_input: str = ""
    height_mm_input: str = ""
    radiator_size_mm_input: str = ""

    @rx.var(cache=False)
    def supported_socket_items(self) -> list[str]:
        return self._list_items("supported_sockets")