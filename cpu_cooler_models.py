"""Request and response models for CPU cooler catalogue endpoints."""

from typing import Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)


SocketName = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=30),
]


class CPUCooler(BaseModel):
    id: int
    category: str
    manufacturer: str
    model: str
    price: float | None = None
    stock: int | None = None
    cooler_type: str
    supported_sockets: list[str]
    height_mm: int | None = None
    radiator_size_mm: int | None = None


class CPUCoolerCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, allow_inf_nan=False)
    category: str = Field(min_length=1, max_length=50)
    manufacturer: str = Field(min_length=1, max_length=100)
    model: str = Field(min_length=1, max_length=100)
    price: float = Field(ge=0)
    stock: int = Field(ge=0)
    cooler_type: str = Field(min_length=1, max_length=10)
    supported_sockets: list[SocketName] = Field(min_length=1)
    height_mm: int | None = Field(default=None, gt=0)
    radiator_size_mm: int | None = Field(default=None, gt=0)

    @field_validator("cooler_type")
    @classmethod
    def validate_cooler_type(cls, value):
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


class CPUCoolerReplace(CPUCoolerCreate):
    pass


class CPUCoolerUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, allow_inf_nan=False)
    category: str | None = Field(default=None, min_length=1, max_length=50)
    manufacturer: str | None = Field(default=None, min_length=1, max_length=100)
    model: str | None = Field(default=None, min_length=1, max_length=100)
    price: float | None = Field(default=None, ge=0)
    stock: int | None = Field(default=None, ge=0)

    cooler_type: str | None = Field(
        default=None, min_length=1, max_length=10
    )
    supported_sockets: list[SocketName] | None = Field(
        default=None, min_length=1
    )
    height_mm: int | None = Field(default=None, gt=0)
    radiator_size_mm: int | None = Field(default=None, gt=0)

    @field_validator(
        "category",
        "manufacturer",
        "model",
        "cooler_type",
        "supported_sockets",
        mode="before",
    )
    @classmethod
    def reject_null_for_required_fields(cls, value):
        if value is None:
            raise ValueError("This field cannot be null")
        return value

    @field_validator("cooler_type")
    @classmethod
    def validate_cooler_type(cls, value):
        if value.lower() not in ("air", "aio"):
            raise ValueError("Cooler type must be Air or AIO")
        return value


class CPUCoolerSearchResponse(BaseModel):
    total: int
    limit: int
    offset: int
    page: int
    total_pages: int
    has_more: bool
    next_offset: int | None
    previous_offset: int | None
    results: list[CPUCooler]