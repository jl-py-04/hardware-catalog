"""Request and response models for case catalogue endpoints."""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator


FormFactor = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=30),
]


class Case(BaseModel):
    id: int
    category: str
    manufacturer: str
    model: str
    price: float | None = None
    stock: int | None = None
    case_type: str
    motherboard_form_factors: list[str]
    psu_form_factors: list[str]
    max_gpu_length_mm: int | None = None
    max_cpu_cooler_height_mm: int | None = None


class CaseCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, allow_inf_nan=False)
    category: str = Field(min_length=1, max_length=50)
    manufacturer: str = Field(min_length=1, max_length=100)
    model: str = Field(min_length=1, max_length=100)
    price: float = Field(ge=0)
    stock: int = Field(ge=0)
    case_type: str = Field(min_length=1, max_length=30)
    motherboard_form_factors: list[FormFactor] = Field(min_length=1)
    psu_form_factors: list[FormFactor] = Field(min_length=1)
    max_gpu_length_mm: int | None = Field(default=None, gt=0)
    max_cpu_cooler_height_mm: int | None = Field(default=None, gt=0)


class CaseReplace(CaseCreate):
    pass


class CaseUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, allow_inf_nan=False)
    category: str | None = Field(default=None, min_length=1, max_length=50)
    manufacturer: str | None = Field(default=None, min_length=1, max_length=100)
    model: str | None = Field(default=None, min_length=1, max_length=100)
    price: float | None = Field(default=None, ge=0)
    stock: int | None = Field(default=None, ge=0)
    case_type: str | None = Field(default=None, min_length=1, max_length=30)
    motherboard_form_factors: list[FormFactor] | None = Field(
        default=None, min_length=1
    )
    psu_form_factors: list[FormFactor] | None = Field(
        default=None, min_length=1
    )
    max_gpu_length_mm: int | None = Field(default=None, gt=0)
    max_cpu_cooler_height_mm: int | None = Field(default=None, gt=0)

    @field_validator(
        "category",
        "manufacturer",
        "model",
        "case_type",
        "motherboard_form_factors",
        "psu_form_factors",
        mode="before",
    )
    @classmethod
    def reject_null_for_required_fields(cls, value):
        if value is None:
            raise ValueError("This field cannot be null")
        return value


class CaseSearchResponse(BaseModel):
    total: int
    limit: int
    offset: int
    page: int
    total_pages: int
    has_more: bool
    next_offset: int | None
    previous_offset: int | None
    results: list[Case]