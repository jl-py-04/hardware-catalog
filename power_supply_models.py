"""Request and response models for power supply catalogue endpoints."""

from pydantic import BaseModel, ConfigDict, Field, field_validator


class PowerSupply(BaseModel):
    id: int
    category: str
    manufacturer: str
    model: str
    price: float | None = None
    stock: int | None = None
    wattage: int
    form_factor: str
    efficiency_rating: str | None = None
    modularity: str


class PowerSupplyCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, allow_inf_nan=False)
    category: str = Field(min_length=1, max_length=50)
    manufacturer: str = Field(min_length=1, max_length=100)
    model: str = Field(min_length=1, max_length=100)
    price: float = Field(ge=0)
    stock: int = Field(ge=0)
    wattage: int = Field(gt=0)
    form_factor: str = Field(min_length=1, max_length=30)
    efficiency_rating: str | None = Field(
        default=None,
        min_length=1,
        max_length=50
    )
    modularity: str = Field(min_length=1, max_length=20)

    @field_validator("modularity")
    @classmethod
    def validate_modularity(cls, value: str) -> str:
        allowed_values = (
            "non-modular",
            "semi-modular",
            "fully modular"
        )
        if value.lower() not in allowed_values:
            raise ValueError(
                "Modularity must be non-modular, semi-modular or fully modular"
            )
        return value


class PowerSupplyReplace(PowerSupplyCreate):
    pass


class PowerSupplyUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, allow_inf_nan=False)
    category: str | None = Field(default=None, min_length=1, max_length=50)
    manufacturer: str | None = Field(default=None, min_length=1, max_length=100)
    model: str | None = Field(default=None, min_length=1, max_length=100)
    price: float | None = Field(default=None, ge=0)
    stock: int | None = Field(default=None, ge=0)
    wattage: int | None = Field(default=None, gt=0)
    form_factor: str | None = Field(default=None, min_length=1, max_length=30)
    efficiency_rating: str | None = Field(
        default=None,
        min_length=1,
        max_length=50
    )
    modularity: str | None = Field(default=None, min_length=1, max_length=20)

    @field_validator(
        "category",
        "manufacturer",
        "model",
        "wattage",
        "form_factor",
        "modularity"
    )
    @classmethod
    def reject_null_required_fields(
        cls, value: str | int | None
    ) -> str | int:
        if value is None:
            raise ValueError("This field cannot be null")
        return value
    
    @field_validator("modularity")
    @classmethod
    def validate_modularity(cls, value: str) -> str:
        allowed_values = (
            "non-modular",
            "semi-modular",
            "fully modular"
        )
        if value.lower() not in allowed_values:
            raise ValueError(
                "Modularity must be non-modular, semi-modular or fully modular"
            )
        return value


class PowerSupplySearchResponse(BaseModel):
    total: int
    limit: int
    offset: int
    page: int
    total_pages: int
    has_more: bool
    next_offset: int | None = None
    previous_offset: int | None = None
    results: list[PowerSupply]