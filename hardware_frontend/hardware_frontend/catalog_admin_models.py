"""Shared input validation for the catalog management forms."""

import json
from decimal import Decimal
from typing import Annotated, Any

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_serializer,
    field_validator,
    model_validator,
)


MAX_INTEGER = 2147483647


def parse_integer(value: Any, *, nullable: bool) -> Any:
    if isinstance(value, str):
        text = value.strip()
        if not text and nullable:
            return None
        try:
            return int(text)
        except ValueError:
            raise ValueError("Enter a whole number.") from None
    return value


class CatalogWriteData(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
        hide_input_in_errors=True,
        allow_inf_nan=False,
    )

    category: str = Field(min_length=1, max_length=50)
    manufacturer: str = Field(min_length=1, max_length=100)
    model: str = Field(min_length=1, max_length=100)
    price: Decimal = Field(
        ge=0, le=Decimal("99999999.99"), max_digits=10, decimal_places=2,
    )
    stock: int = Field(ge=0, le=MAX_INTEGER, strict=True)

    @field_validator("price", mode="before")
    @classmethod
    def reject_boolean_price(cls, value: Any) -> Any:
        if isinstance(value, bool):
            raise ValueError("Enter a valid price.")
        return value

    @field_validator("stock", mode="before")
    @classmethod
    def parse_stock(cls, value: Any) -> Any:
        return parse_integer(value, nullable=False)

    @field_serializer("price", when_used="json")
    def serialize_price(self, value: Decimal) -> float:
        return float(value)


class CatalogStockUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    stock: int | None = Field(ge=0, le=MAX_INTEGER, strict=True)

    @field_validator("stock", mode="before")
    @classmethod
    def parse_stock(cls, value: Any) -> Any:
        return parse_integer(value, nullable=True)


class CPUWriteData(CatalogWriteData):
    socket: str | None = Field(default=None, min_length=1, max_length=30)
    cores: int | None = Field(default=None, ge=1, le=MAX_INTEGER, strict=True)
    threads: int | None = Field(default=None, ge=1, le=MAX_INTEGER, strict=True)

    @field_validator("cores", "threads", mode="before")
    @classmethod
    def parse_optional_integer(cls, value: Any) -> Any:
        return parse_integer(value, nullable=True)

    @field_validator("socket", mode="before")
    @classmethod
    def parse_socket(cls, value: Any) -> Any:
        if isinstance(value, str) and not value.strip():
            return None
        return value


class GPUWriteData(CatalogWriteData):
    vram_gb: int | None = Field(default=None, ge=1, le=MAX_INTEGER, strict=True)
    power_watts: int | None = Field(default=None, ge=1, le=MAX_INTEGER, strict=True)

    @field_validator("vram_gb", "power_watts", mode="before")
    @classmethod
    def parse_optional_integer(cls, value: Any) -> Any:
        return parse_integer(value, nullable=True)


class MotherboardWriteData(CatalogWriteData):
    socket: str = Field(min_length=1, max_length=30)
    chipset: str = Field(min_length=1, max_length=50)
    form_factor: str = Field(min_length=1, max_length=30)
    memory_type: str = Field(min_length=1, max_length=20)
    memory_slots: int = Field(ge=1, le=MAX_INTEGER, strict=True)
    max_memory_gb: int = Field(ge=1, le=MAX_INTEGER, strict=True)

    @field_validator("memory_slots", "max_memory_gb", mode="before")
    @classmethod
    def parse_required_integer(cls, value: Any) -> Any:
        return parse_integer(value, nullable=False)


class RAMWriteData(CatalogWriteData):
    memory_type: str = Field(min_length=1, max_length=20)
    capacity_gb: int = Field(ge=1, le=MAX_INTEGER, strict=True)
    speed_mts: int = Field(ge=1, le=MAX_INTEGER, strict=True)
    modules: int = Field(ge=1, le=MAX_INTEGER, strict=True)

    @field_validator("capacity_gb", "speed_mts", "modules", mode="before")
    @classmethod
    def parse_required_integer(cls, value: Any) -> Any:
        return parse_integer(value, nullable=False)


class StorageWriteData(CatalogWriteData):
    storage_type: str = Field(min_length=1, max_length=10)
    capacity_gb: int = Field(ge=1, le=MAX_INTEGER, strict=True)
    interface: str = Field(min_length=1, max_length=30)
    form_factor: str = Field(min_length=1, max_length=30)
    read_speed_mbps: int | None = Field(default=None, ge=1, le=MAX_INTEGER, strict=True)
    write_speed_mbps: int | None = Field(default=None, ge=1, le=MAX_INTEGER, strict=True)

    @field_validator("capacity_gb", mode="before")
    @classmethod
    def parse_capacity(cls, value: Any) -> Any:
        return parse_integer(value, nullable=False)

    @field_validator("read_speed_mbps", "write_speed_mbps", mode="before")
    @classmethod
    def parse_optional_integer(cls, value: Any) -> Any:
        return parse_integer(value, nullable=True)

    @field_validator("storage_type")
    @classmethod
    def validate_storage_type(cls, value: str) -> str:
        if value.upper() not in ("SSD", "HDD"):
            raise ValueError("Storage type must be SSD or HDD")
        return value


class PowerSupplyWriteData(CatalogWriteData):
    wattage: int = Field(ge=1, le=MAX_INTEGER, strict=True)
    form_factor: str = Field(min_length=1, max_length=30)
    efficiency_rating: str | None = Field(default=None, min_length=1, max_length=50)
    modularity: str = Field(min_length=1, max_length=20)

    @field_validator("wattage", mode="before")
    @classmethod
    def parse_wattage(cls, value: Any) -> Any:
        return parse_integer(value, nullable=False)

    @field_validator("efficiency_rating", mode="before")
    @classmethod
    def parse_efficiency_rating(cls, value: Any) -> Any:
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @field_validator("modularity")
    @classmethod
    def validate_modularity(cls, value: str) -> str:
        allowed_values = ("non-modular", "semi-modular", "fully modular")
        if value.lower() not in allowed_values:
            raise ValueError("Modularity must be non-modular, semi-modular or fully modular")
        return value


CaseFormFactor = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=30),
]


class CaseWriteData(CatalogWriteData):
    case_type: str = Field(min_length=1, max_length=30)
    motherboard_form_factors: list[CaseFormFactor] = Field(min_length=1)
    psu_form_factors: list[CaseFormFactor] = Field(min_length=1)
    max_gpu_length_mm: int | None = Field(default=None, ge=1, le=MAX_INTEGER, strict=True)
    max_cpu_cooler_height_mm: int | None = Field(default=None, ge=1, le=MAX_INTEGER, strict=True)

    @field_validator("motherboard_form_factors", "psu_form_factors", mode="before")
    @classmethod
    def parse_form_factors(cls, value: Any) -> Any:
        return parse_json_list(value)

    @field_validator("max_gpu_length_mm", "max_cpu_cooler_height_mm", mode="before")
    @classmethod
    def parse_optional_integer(cls, value: Any) -> Any:
        return parse_integer(value, nullable=True)


def parse_json_list(value: Any) -> list[Any]:
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except (ValueError, RecursionError):
            raise ValueError("Enter a valid list.") from None
    if not isinstance(value, list):
        raise ValueError("Enter a list of values.")
    return value


SocketName = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=30),
]


class CPUCoolerWriteData(CatalogWriteData):
    cooler_type: str = Field(min_length=1, max_length=10)
    supported_sockets: list[SocketName] = Field(min_length=1)
    height_mm: int | None = Field(default=None, ge=1, le=MAX_INTEGER, strict=True)
    radiator_size_mm: int | None = Field(default=None, ge=1, le=MAX_INTEGER, strict=True)

    @field_validator("supported_sockets", mode="before")
    @classmethod
    def parse_supported_sockets(cls, value: Any) -> Any:
        return parse_json_list(value)

    @field_validator("height_mm", "radiator_size_mm", mode="before")
    @classmethod
    def parse_optional_integer(cls, value: Any) -> Any:
        return parse_integer(value, nullable=True)

    @field_validator("cooler_type")
    @classmethod
    def validate_cooler_type(cls, value: str) -> str:
        if value.lower() not in ("air", "aio"):
            raise ValueError("Cooler type must be Air or AIO")
        return value

    @model_validator(mode="after")
    def validate_dimensions(self):
        if self.cooler_type.lower() == "air":
            if self.radiator_size_mm is not None:
                raise ValueError("Air coolers cannot have a radiator size")

        if self.cooler_type.lower() == "aio":
            if self.height_mm is not None:
                raise ValueError("AIO coolers cannot have an air cooler height")

        return self


class CaseFanWriteData(CatalogWriteData):
    size_mm: int = Field(ge=1, le=MAX_INTEGER, strict=True)
    max_rpm: int = Field(ge=1, le=MAX_INTEGER, strict=True)
    pwm: bool = Field(strict=True)

    @field_validator("size_mm", "max_rpm", mode="before")
    @classmethod
    def parse_required_integer(cls, value: Any) -> Any:
        return parse_integer(value, nullable=False)

    @field_validator("pwm", mode="before")
    @classmethod
    def parse_pwm(cls, value: Any) -> Any:
        if isinstance(value, str):
            text = value.strip()
            if text == "True":
                return True
            if text == "False":
                return False
            raise ValueError("Choose Yes or No.")
        return value