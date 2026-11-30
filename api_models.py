"""Response models for general API endpoints."""

from pydantic import BaseModel


class APIMessage(BaseModel):
    message: str