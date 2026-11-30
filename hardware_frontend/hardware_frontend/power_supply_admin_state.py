"""Power-supply-specific configuration for the shared catalog management state."""

from typing import ClassVar

import reflex as rx
from pydantic import BaseModel
from reflex_base.event import EventHandler

from .catalog_admin_models import PowerSupplyWriteData
from .catalog_admin_state import CatalogAdminState
from .power_supply_state import PowerSupplyData, PowerSupplyState


class PowerSupplyAdminState(CatalogAdminState, rx.State):
    RESOURCE: ClassVar[str] = "power-supplies"
    DEFAULT_CATEGORY: ClassVar[str] = "power_supply"
    ITEM_LABEL: ClassVar[str] = "Power supply"
    WRITE_MODEL: ClassVar[type[BaseModel]] = PowerSupplyWriteData
    RESPONSE_MODEL: ClassVar[type[BaseModel]] = PowerSupplyData
    REFRESH_EVENT: ClassVar[EventHandler] = PowerSupplyState.load_power_supplies

    category_input: str = "power_supply"
    wattage_input: str = ""
    form_factor_input: str = ""
    efficiency_rating_input: str = ""
    modularity_input: str = ""