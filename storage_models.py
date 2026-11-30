"""Request and response models for storage catalogue endpoints."""

from pydantic import BaseModel, ConfigDict, Field, field_validator


class Storage(BaseModel):
    id: int
    category: str
    manufacturer: str
    model: str
    price: float | None = None
    stock: int | None = None
    storage_type: str
    capacity_gb: int
    interface: str
    form_factor: str
    read_speed_mbps: int | None = None
    write_speed_mbps: int | None = None


class StorageCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, allow_inf_nan=False)
    category: str = Field(min_length=1, max_length=50)
    manufacturer: str = Field(min_length=1, max_length=100)
    model: str = Field(min_length=1, max_length=100)
    price: float = Field(ge=0)
    stock: int = Field(ge=0)
    storage_type: str = Field(min_length=1, max_length=10)
    capacity_gb: int = Field(gt=0)
    interface: str = Field(min_length=1, max_length=30)
    form_factor: str = Field(min_length=1, max_length=30)
    read_speed_mbps: int | None = Field(default=None, gt=0)
    write_speed_mbps: int | None = Field(default=None, gt=0)

    @field_validator("storage_type")
    @classmethod
    def validate_storage_type(cls, value: str) -> str:
        if value.upper() not in ("SSD", "HDD"):
            raise ValueError("Storage type must be SSD or HDD")
        return value


class StorageReplace(StorageCreate):
    pass


class StorageUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, allow_inf_nan=False)
    category: str | None = Field(default=None, min_length=1, max_length=50)
    manufacturer: str | None = Field(default=None, min_length=1, max_length=100)
    model: str | None = Field(default=None, min_length=1, max_length=100)
    price: float | None = Field(default=None, ge=0)
    stock: int | None = Field(default=None, ge=0)
    storage_type: str | None = Field(default=None, min_length=1, max_length=10)
    capacity_gb: int | None = Field(default=None, gt=0)
    interface: str | None = Field(default=None, min_length=1, max_length=30)
    form_factor: str | None = Field(default=None, min_length=1, max_length=30)
    read_speed_mbps: int | None = Field(default=None, gt=0)
    write_speed_mbps: int | None = Field(default=None, gt=0)

    @field_validator(
        "category",
        "manufacturer",
        "model",
        "storage_type",
        "capacity_gb",
        "interface",
        "form_factor"
    )
    @classmethod
    def reject_null_required_fields(
        cls, value: str | int | None
    ) -> str | int:
        if value is None:
            raise ValueError("This field cannot be null")
        return value

    @field_validator("storage_type")
    @classmethod
    def validate_storage_type(cls, value: str) -> str:
        if value.upper() not in ("SSD", "HDD"):
            raise ValueError("Storage type must be SSD or HDD")
        return value


class StorageSearchResponse(BaseModel):
    total: int
    limit: int
    offset: int
    page: int
    total_pages: int
    has_more: bool
    next_offset: int | None = None
    previous_offset: int | None = None
    results: list[Storage]