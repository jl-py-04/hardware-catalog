"""Case-specific configuration for the shared catalog list-management state."""

from typing import ClassVar

import reflex as rx
from pydantic import BaseModel
from reflex_base.event import EventHandler

from .catalog_admin_models import CaseWriteData
from .catalog_admin_list_state import CatalogListAdminState
from .case_state import CaseData, CaseState


class CaseAdminState(CatalogListAdminState, rx.State):
    RESOURCE: ClassVar[str] = "cases"
    DEFAULT_CATEGORY: ClassVar[str] = "case"
    ITEM_LABEL: ClassVar[str] = "Case"
    WRITE_MODEL: ClassVar[type[BaseModel]] = CaseWriteData
    RESPONSE_MODEL: ClassVar[type[BaseModel]] = CaseData
    REFRESH_EVENT: ClassVar[EventHandler] = CaseState.load_cases
    LIST_FIELDS: ClassVar[tuple[str, ...]] = (
        "motherboard_form_factors", "psu_form_factors",
    )

    category_input: str = "case"
    case_type_input: str = ""
    motherboard_form_factors_input: str = ""
    psu_form_factors_input: str = ""
    max_gpu_length_mm_input: str = ""
    max_cpu_cooler_height_mm_input: str = ""

    @rx.var(cache=False)
    def motherboard_form_factor_items(self) -> list[str]:
        return self._list_items("motherboard_form_factors")

    @rx.var(cache=False)
    def psu_form_factor_items(self) -> list[str]:
        return self._list_items("psu_form_factors")