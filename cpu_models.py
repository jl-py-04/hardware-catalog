"""Request and response models for CPU catalogue endpoints."""

from pydantic import BaseModel, ConfigDict, Field, field_validator


class CPU(BaseModel):
    id: int
    category: str
    manufacturer: str
    model: str
    price: float | None = None
    stock: int | None = None
    socket: str | None = None
    cores: int | None = None
    threads: int | None = None


class CPUCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, allow_inf_nan=False)
    category: str = Field(min_length=1, max_length=50)
    manufacturer: str = Field(min_length=1, max_length=100)
    model: str = Field(min_length=1, max_length=100)
    price: float = Field(ge=0)
    stock: int = Field(ge=0)
    socket: str | None = Field(default=None, min_length=1, max_length=30)
    cores: int | None = Field(default=None, gt=0)
    threads: int | None = Field(default=None, gt=0)


class CPUReplace(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, allow_inf_nan=False)
    category: str = Field(min_length=1, max_length=50)
    manufacturer: str = Field(min_length=1, max_length=100)
    model: str = Field(min_length=1, max_length=100)
    price: float = Field(ge=0)
    stock: int = Field(ge=0)
    socket: str | None = Field(default=None, min_length=1, max_length=30)
    cores: int | None = Field(default=None, gt=0)
    threads: int | None = Field(default=None, gt=0)


class CPUUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, allow_inf_nan=False)
    category: str | None = Field(default=None, min_length=1, max_length=50)
    manufacturer: str | None = Field(default=None, min_length=1, max_length=100)
    model: str | None = Field(default=None, min_length=1, max_length=100)
    price: float | None = Field(default=None, ge=0)
    stock: int | None = Field(default=None, ge=0)
    socket: str | None = Field(default=None, min_length=1, max_length=30)
    cores: int | None = Field(default=None, gt=0)
    threads: int | None = Field(default=None, gt=0)
    @field_validator("category", "manufacturer", "model")
    @classmethod
    def reject_null_text(cls, value: str | None) -> str:
        if value is None:
            raise ValueError("This field cannot be null")
        return value


class CPUSearchResponse(BaseModel):
    total: int
    limit: int
    offset: int
    page: int
    total_pages: int
    has_more: bool
    next_offset: int | None = None
    previous_offset: int | None = None
    results: list[CPU]   


