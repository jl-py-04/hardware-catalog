"""Request and response models for RAM catalogue endpoints."""

from pydantic import BaseModel, ConfigDict, Field, field_validator


class RAM(BaseModel):
    id: int
    category: str
    manufacturer: str
    model: str
    price: float | None = None
    stock: int | None = None
    memory_type: str
    capacity_gb: int
    speed_mts: int
    modules: int


class RAMCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, allow_inf_nan=False)
    category: str = Field(min_length=1, max_length=50)
    manufacturer: str = Field(min_length=1, max_length=100)
    model: str = Field(min_length=1, max_length=100)
    price: float = Field(ge=0)
    stock: int = Field(ge=0)
    memory_type: str = Field(min_length=1, max_length=20)
    capacity_gb: int = Field(gt=0)
    speed_mts: int = Field(gt=0)
    modules: int = Field(gt=0)


class RAMReplace(RAMCreate):
    pass


class RAMUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, allow_inf_nan=False)
    category: str | None = Field(default=None, min_length=1, max_length=50)
    manufacturer: str | None = Field(default=None, min_length=1, max_length=100)
    model: str | None = Field(default=None, min_length=1, max_length=100)
    price: float | None = Field(default=None, ge=0)
    stock: int | None = Field(default=None, ge=0)
    memory_type: str | None = Field(default=None, min_length=1, max_length=20)
    capacity_gb: int | None = Field(default=None, gt=0)
    speed_mts: int | None = Field(default=None, gt=0)
    modules: int | None = Field(default=None, gt=0)

    @field_validator(
        "category",
        "manufacturer",
        "model",
        "memory_type",
        "capacity_gb",
        "speed_mts",
        "modules"
    )
    @classmethod
    def reject_null_required_fields(
        cls, value: str | int | None
    ) -> str | int:
        if value is None:
            raise ValueError("This field cannot be null")
        return value


class RAMSearchResponse(BaseModel):
    total: int
    limit: int
    offset: int
    page: int
    total_pages: int
    has_more: bool
    next_offset: int | None = None
    previous_offset: int | None = None
    results: list[RAM]