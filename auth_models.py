"""Request and response models for authentication and account management."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, SecretStr, field_validator


class UserCreate(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        hide_input_in_errors=True,
    )

    username: str = Field(
        min_length=3,
        max_length=30,
        pattern=r"^[a-z0-9_]+$",
        strict=True,
    )
    password: SecretStr = Field(
        min_length=15,
        max_length=128,
        exclude=True,
        repr=False,
    )

    @field_validator("username", mode="before")
    @classmethod
    def normalize_username(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip().lower()
        return value


class UserPublic(BaseModel):
    id: int
    username: str
    is_active: bool
    is_admin: bool
    created_at: datetime


class UserInDB(UserPublic):
    model_config = ConfigDict(hide_input_in_errors=True)

    password_hash: SecretStr = Field(
        min_length=1,
        exclude=True,
        repr=False,
    )


class Token(BaseModel):
    access_token: str = Field(repr=False)
    token_type: Literal["bearer"] = "bearer"


class UserDeleteRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    current_password: SecretStr = Field(
        min_length=1, max_length=128, exclude=True, repr=False
    )
    confirmation: Literal["DELETE"]