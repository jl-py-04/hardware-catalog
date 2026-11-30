"""Request and response models for case fan catalogue endpoints."""

from pydantic import BaseModel, ConfigDict, Field, field_validator


class CaseFan(BaseModel):
    id: int
    category: str
    manufacturer: str
    model: str
    price: float | None = None
    stock: int | None = None
    size_mm: int
    max_rpm: int
    pwm: bool


class CaseFanCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, allow_inf_nan=False)
    category: str = Field(min_length=1, max_length=50)
    manufacturer: str = Field(min_length=1, max_length=100)
    model: str = Field(min_length=1, max_length=100)
    price: float = Field(ge=0)
    stock: int = Field(ge=0)
    size_mm: int = Field(gt=0)
    max_rpm: int = Field(gt=0)
    pwm: bool


class CaseFanReplace(CaseFanCreate):
    pass


class CaseFanUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, allow_inf_nan=False)
    category: str | None = Field(default=None, min_length=1, max_length=50)
    manufacturer: str | None = Field(default=None, min_length=1, max_length=100)
    model: str | None = Field(default=None, min_length=1, max_length=100)
    price: float | None = Field(default=None, ge=0)
    stock: int | None = Field(default=None, ge=0)
    size_mm: int | None = Field(default=None, gt=0)
    max_rpm: int | None = Field(default=None, gt=0)
    pwm: bool | None = None

    @field_validator(
        "category",
        "manufacturer",
        "model",
        "size_mm",
        "max_rpm",
        "pwm",
        mode="before",
    )
    @classmethod
    def reject_null_for_required_fields(cls, value):
        if value is None:
            raise ValueError("This field cannot be null")
        return value


class CaseFanSearchResponse(BaseModel):
    total: int
    limit: int
    offset: int
    page: int
    total_pages: int
    has_more: bool
    next_offset: int | None = None
    previous_offset: int | None = None
    results: list[CaseFan]