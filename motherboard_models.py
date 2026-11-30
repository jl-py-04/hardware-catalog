"""Request and response models for motherboard catalogue endpoints."""

from pydantic import BaseModel, ConfigDict, Field, field_validator


class Motherboard(BaseModel):
    id: int
    category: str
    manufacturer: str
    model: str
    price: float | None = None
    stock: int | None = None
    socket: str
    chipset: str
    form_factor: str
    memory_type: str
    memory_slots: int
    max_memory_gb: int


class MotherboardCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, allow_inf_nan=False)
    category: str = Field(min_length=1, max_length=50)
    manufacturer: str = Field(min_length=1, max_length=100)
    model: str = Field(min_length=1, max_length=100)
    price: float = Field(ge=0)
    stock: int = Field(ge=0)
    socket: str = Field(min_length=1, max_length=30)
    chipset: str = Field(min_length=1, max_length=50)
    form_factor: str = Field(min_length=1, max_length=30)
    memory_type: str = Field(min_length=1, max_length=20)
    memory_slots: int = Field(gt=0)
    max_memory_gb: int = Field(gt=0)


class MotherboardReplace(MotherboardCreate):
    pass  


class MotherboardUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, allow_inf_nan=False)
    category: str | None = Field(default=None, min_length=1, max_length=50)
    manufacturer: str | None = Field(default=None, min_length=1, max_length=100)
    model: str | None = Field(default=None, min_length=1, max_length=100)
    price: float | None = Field(default=None, ge=0)
    stock: int | None = Field(default=None, ge=0)
    socket: str | None = Field(default=None, min_length=1, max_length=30)
    chipset: str | None = Field(default=None, min_length=1, max_length=50)
    form_factor: str | None = Field(default=None, min_length=1, max_length=30)
    memory_type: str | None = Field(default=None, min_length=1, max_length=20)
    memory_slots: int | None = Field(default=None, gt=0)
    max_memory_gb: int | None = Field(default=None, gt=0)

    @field_validator(
        "category",
        "manufacturer",
        "model",
        "socket",
        "chipset",
        "form_factor",
        "memory_type",
        "memory_slots",
        "max_memory_gb"
    )
    @classmethod
    def reject_null_required_fields(
        cls, value: str | int | None
    ) -> str | int:
        if value is None:
            raise ValueError("This field cannot be null")
        return value


class MotherboardSearchResponse(BaseModel):
    total: int
    limit: int
    offset: int
    page: int
    total_pages: int
    has_more: bool
    next_offset: int | None = None
    previous_offset: int | None = None
    results: list[Motherboard]

