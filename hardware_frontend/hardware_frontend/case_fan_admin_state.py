"""Case-fan-specific configuration for the shared catalog management state."""

from typing import ClassVar

import reflex as rx
from pydantic import BaseModel
from reflex_base.event import EventHandler

from .catalog_admin_models import CaseFanWriteData
from .catalog_admin_state import CatalogAdminState
from .case_fan_state import CaseFanData, CaseFanState


class CaseFanAdminState(CatalogAdminState, rx.State):
    RESOURCE: ClassVar[str] = "case-fans"
    DEFAULT_CATEGORY: ClassVar[str] = "case_fan"
    ITEM_LABEL: ClassVar[str] = "Case fan"
    WRITE_MODEL: ClassVar[type[BaseModel]] = CaseFanWriteData
    RESPONSE_MODEL: ClassVar[type[BaseModel]] = CaseFanData
    REFRESH_EVENT: ClassVar[EventHandler] = CaseFanState.load_case_fans

    category_input: str = "case_fan"
    size_mm_input: str = ""
    max_rpm_input: str = ""
    pwm_input: str = ""