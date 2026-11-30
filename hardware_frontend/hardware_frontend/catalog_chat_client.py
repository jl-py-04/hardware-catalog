"""Send public catalog chat requests from the Reflex backend to FastAPI."""

import json
from typing import Literal, Self

import httpx
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

API_URL = "http://127.0.0.1:8000"
_MAX_RESPONSE_BYTES = 40_000

CatalogResource = Literal[
    "cpus", "gpus", "motherboards", "ram", "storage",
    "power-supplies", "cases", "cpu-coolers", "case-fans",
]


class ChatSourceData(BaseModel):
    model_config = ConfigDict(
        strict=True, extra="forbid", str_strip_whitespace=True, hide_input_in_errors=True,
    )

    resource: CatalogResource
    id: int = Field(ge=1, le=2_147_483_647)
    manufacturer: str = Field(min_length=1, max_length=100)
    model: str = Field(min_length=1, max_length=100)


class ChatResponseData(BaseModel):
    model_config = ConfigDict(
        strict=True, extra="forbid", str_strip_whitespace=True, hide_input_in_errors=True,
    )

    answer: str = Field(min_length=1, max_length=2000)
    sources: list[ChatSourceData] = Field(default_factory=list, max_length=5)

    @model_validator(mode="after")
    def validate_sources(self) -> Self:
        identities = [(source.resource, source.id) for source in self.sources]
        if len(identities) != len(set(identities)):
            raise ValueError("Product references must be unique.")
        return self


class ChatAPIError(RuntimeError):
    def __init__(
        self,
        message: str,
        status_code: int | None = None,
        retry_after: int | None = None,
    ):
        self.message = message
        self.status_code = status_code
        self.retry_after = retry_after
        super().__init__(message)


def _retry_after(response: httpx.Response) -> int | None:
    value = response.headers.get("Retry-After", "").strip()
    if not value.isascii() or not value.isdigit() or len(value) > 5:
        return None
    seconds = int(value)
    return seconds if 1 <= seconds <= 86_400 else None


def send_chat_message(
    message: str,
    history: list[dict[str, str]],
) -> ChatResponseData:
    messages = {
        400: "The chat request could not be processed.",
        408: "The chat request took too long to arrive. Please try again.",
        413: "Your conversation is too large. Please start a new chat.",
        415: "The chat request could not be sent correctly.",
        422: "Please check your message and chat history.",
        429: "The catalog assistant has reached its request limit. Please try again later.",
        502: "The catalog assistant returned an invalid response. Please try again later.",
        503: "The catalog assistant is temporarily unavailable.",
        504: "The catalog assistant took too long to respond. Please try again later.",
    }

    try:
        with httpx.Client(
            timeout=httpx.Timeout(60.0, connect=5.0),
            follow_redirects=False,
            trust_env=False,
        ) as client:
            with client.stream(
                "POST",
                f"{API_URL}/chat",
                headers={"Accept": "application/json"},
                json={"message": message, "history": history},
            ) as response:
                if response.status_code != 200:
                    raise ChatAPIError(
                        messages.get(response.status_code, "The catalog assistant is temporarily unavailable."),
                        response.status_code,
                        _retry_after(response) if response.status_code == 429 else None,
                    )
                raw = bytearray()
                for chunk in response.iter_bytes(chunk_size=8192):
                    if len(raw) + len(chunk) > _MAX_RESPONSE_BYTES:
                        raise ChatAPIError("Invalid chat response.", 502)
                    raw.extend(chunk)
    except httpx.TimeoutException:
        raise ChatAPIError("The catalog assistant took too long to respond.", 504) from None
    except httpx.HTTPError:
        raise ChatAPIError("The catalog assistant could not be reached.") from None
    except (TypeError, ValueError, RecursionError):
        raise ChatAPIError("Please check your message and chat history.", 422) from None

    try:
        return ChatResponseData.model_validate(json.loads(raw))
    except (ValueError, ValidationError, RecursionError):
        raise ChatAPIError("Invalid chat response.", 502) from None