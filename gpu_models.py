"""Request and response models for GPU catalogue endpoints."""

from pydantic import BaseModel, ConfigDict, Field, field_validator


class GPU(BaseModel):
    id: int
    category: str
    manufacturer: str
    model: str
    price: float | None = None
    stock: int | None = None
    vram_gb: int | None = None
    power_watts: int | None = None


class GPUCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, allow_inf_nan=False)
    category: str = Field(min_length=1, max_length=50)
    manufacturer: str = Field(min_length=1, max_length=100)
    model: str = Field(min_length=1, max_length=100)
    price: float = Field(ge=0)
    stock: int = Field(ge=0)
    vram_gb: int | None = Field(default=None, gt=0)
    power_watts: int | None = Field(default=None, gt=0)

class GPUReplace(GPUCreate):
    pass


class GPUUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, allow_inf_nan=False)
    category: str | None = Field(default=None, min_length=1, max_length=50)
    manufacturer: str | None = Field(default=None, min_length=1, max_length=100)
    model: str | None = Field(default=None, min_length=1, max_length=100)
    price: float | None = Field(default=None, ge=0)
    stock: int | None = Field(default=None, ge=0)
    vram_gb: int | None = Field(default=None, gt=0)
    power_watts: int | None = Field(default=None, gt=0)

    @field_validator("category", "manufacturer", "model")
    @classmethod
    def reject_null_text(cls, value: str | None) -> str:
        if value is None:
            raise ValueError("This field cannot be null")
        return value


class GPUSearchResponse(BaseModel):
    total: int
    limit: int
    offset: int
    page: int
    total_pages: int
    has_more: bool
    next_offset: int | None = None
    previous_offset: int | None = None
    results: list[GPU]