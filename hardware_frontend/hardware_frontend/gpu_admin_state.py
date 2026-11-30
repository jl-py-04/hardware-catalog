"""GPU-specific configuration for the shared catalog management state."""

from typing import ClassVar

import reflex as rx
from pydantic import BaseModel
from reflex_base.event import EventHandler

from .catalog_admin_models import GPUWriteData
from .catalog_admin_state import CatalogAdminState
from .gpu_state import GPUData, GPUState


class GPUAdminState(CatalogAdminState, rx.State):
    RESOURCE: ClassVar[str] = "gpus"
    DEFAULT_CATEGORY: ClassVar[str] = "gpu"
    ITEM_LABEL: ClassVar[str] = "GPU"
    WRITE_MODEL: ClassVar[type[BaseModel]] = GPUWriteData
    RESPONSE_MODEL: ClassVar[type[BaseModel]] = GPUData
    REFRESH_EVENT: ClassVar[EventHandler] = GPUState.load_gpus

    category_input: str = "gpu"
    vram_gb_input: str = ""
    power_watts_input: str = ""