"""HTTP helper for authenticated catalog management."""

from typing import Any, Literal, TypeVar

import httpx
from pydantic import BaseModel, SecretStr, ValidationError

from .auth_client import API_URL


ResponseModel = TypeVar("ResponseModel", bound=BaseModel)
CatalogMethod = Literal["GET", "POST", "PUT", "PATCH", "DELETE"]
CATALOG_RESOURCES = (
    "cpus", "gpus", "motherboards", "ram", "storage",
    "power-supplies", "cases", "cpu-coolers", "case-fans",
)


class CatalogAPIError(Exception):
    def __init__(self, message: str, status_code: int | None = None):
        self.message = message
        self.status_code = status_code
        super().__init__(message)


def catalog_request(
    method: CatalogMethod,
    resource: str,
    access_token: SecretStr,
    response_model: type[ResponseModel],
    *,
    item_id: int | None = None,
    data: dict[str, Any] | None = None,
) -> ResponseModel:
    if method not in ("GET", "POST", "PUT", "PATCH", "DELETE"):
        raise CatalogAPIError("Invalid catalog request.")
    if resource not in CATALOG_RESOURCES:
        raise CatalogAPIError("Invalid catalog request.")
    if not isinstance(access_token, SecretStr) or not access_token.get_secret_value():
        raise CatalogAPIError("Please log in again.", 401)

    if method == "POST":
        if item_id is not None:
            raise CatalogAPIError("Invalid catalog request.")
    elif type(item_id) is not int or not 1 <= item_id <= 2147483647:
        raise CatalogAPIError("Please choose a valid item ID.")

    if method in ("GET", "DELETE"):
        if data is not None:
            raise CatalogAPIError("Invalid catalog request.")
    elif not isinstance(data, dict) or not data:
        raise CatalogAPIError("Please provide item data.", 400)

    path = f"/{resource}"
    if item_id is not None:
        path += f"/{item_id}"

    headers = {
        "Accept": "application/json",
        "Authorization": f"Bearer {access_token.get_secret_value()}",
    }
    try:
        with httpx.Client(
            timeout=10.0,
            follow_redirects=False,
            trust_env=False,
        ) as client:
            response = client.request(
                method,
                f"{API_URL}{path}",
                headers=headers,
                json=data,
            )
    except httpx.HTTPError:
        raise CatalogAPIError("Catalog service is unavailable.") from None
    except (TypeError, ValueError):
        raise CatalogAPIError("Please check the item data.", 422) from None

    status_code = response.status_code
    expected_status = 201 if method == "POST" else 200
    if status_code != expected_status:
        messages = {
            400: "Please check the item data.",
            401: "Your session has expired. Please log in again.",
            403: "Administrator access is required.",
            404: "The item was not found.",
            422: "Please check the item data.",
        }
        raise CatalogAPIError(
            messages.get(status_code, "Catalog request failed."), status_code,
        )

    try:
        payload = response.json()
        if not isinstance(payload, dict):
            raise ValueError
        response_id = payload.get("id")
        if type(response_id) is not int or response_id <= 0:
            raise ValueError
        if item_id is not None and response_id != item_id:
            raise ValueError
        return response_model.model_validate(payload)
    except (ValueError, ValidationError):
        raise CatalogAPIError("Invalid catalog response.", status_code) from None