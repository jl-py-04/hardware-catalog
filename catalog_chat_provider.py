"""Request bounded JSON responses from Groq for the catalog assistant."""

import asyncio
import json
import logging
from os import getenv

import httpx

from catalog_chat_deadline import ChatDeadline, ChatDeadlineExceeded


_LOGGER = logging.getLogger(__name__)

_API_URL = "https://api.groq.com/openai/v1/chat/completions"
_MODEL = "openai/gpt-oss-20b"
_MAX_INPUT_CHARACTERS = 24_000
_MAX_RESPONSE_BYTES = 64_000
_MAX_CONTENT_CHARACTERS = 12_000


class ChatProviderError(RuntimeError):
    def __init__(self, message: str, status_code: int = 503):
        self.message = message
        self.status_code = status_code
        super().__init__(message)


def _reject_json_constant(value: str) -> None:
    raise ValueError("Invalid JSON number.")


def request_chat_json(
    system_prompt: str,
    payload: dict[str, object],
    *,
    response_schema: dict[str, object] | None = None,
    deadline: ChatDeadline | None = None,
) -> dict[str, object]:
    if getenv("CATALOG_CHAT_ENABLED", "false").strip().lower() != "true":
        raise ChatProviderError("The catalog assistant is currently unavailable.")
    api_key = getenv("GROQ_API_KEY", "").strip()
    if not api_key:
        raise ChatProviderError("The catalog assistant is currently unavailable.")

    deadline = deadline if deadline is not None else ChatDeadline.start()
    deadline.check()

    try:
        if not isinstance(system_prompt, str) or not system_prompt.strip():
            raise ValueError
        if not isinstance(payload, dict):
            raise ValueError
        user_content = json.dumps(payload, ensure_ascii=False, allow_nan=False)
        system_content = system_prompt + "\nReturn only a JSON object."
        response_format: dict[str, object] = {"type": "json_object"}
        schema_content = ""
        if response_schema is not None:
            if not isinstance(response_schema, dict):
                raise ValueError
            properties = response_schema.get("properties")
            required = response_schema.get("required")
            if (
                response_schema.get("type") != "object"
                or not isinstance(properties, dict)
                or not all(isinstance(name, str) for name in properties)
                or not isinstance(required, list)
                or not all(isinstance(name, str) for name in required)
                or len(required) != len(set(required))
                or set(required) != set(properties)
                or response_schema.get("additionalProperties") is not False
            ):
                raise ValueError
            schema_parts = []
            schema_size = 0
            for chunk in json.JSONEncoder(ensure_ascii=False, allow_nan=False).iterencode(response_schema):
                schema_size += len(chunk)
                if len(system_content) + len(user_content) + schema_size > _MAX_INPUT_CHARACTERS:
                    raise ValueError
                schema_parts.append(chunk)
            schema_content = "".join(schema_parts)
            response_format = {
                "type": "json_schema",
                "json_schema": {
                    "name": "catalog_search_plan",
                    "strict": True,
                    "schema": json.loads(schema_content),
                },
            }
        if len(system_content) + len(user_content) + len(schema_content) > _MAX_INPUT_CHARACTERS:
            raise ValueError
    except (ValueError, TypeError, RecursionError):
        _LOGGER.warning("Catalog chat provider failure reason=request_preparation")
        raise ChatProviderError("The catalog assistant cannot process this request.") from None

    deadline.check()
    try:
        raw = asyncio.run(
            _request_provider_bytes(
                api_key,
                system_content,
                user_content,
                response_format,
                deadline,
            )
        )
    except httpx.TimeoutException:
        raise ChatProviderError("The catalog assistant took too long to respond.", 504) from None
    except (httpx.HTTPError, UnicodeError):
        _LOGGER.warning("Catalog chat provider failure reason=transport_or_encoding")
        raise ChatProviderError("The catalog assistant is temporarily unavailable.") from None
    deadline.check()

    stage = "envelope_json"
    try:
        envelope = json.loads(raw, parse_constant=_reject_json_constant)
        stage = "envelope_shape"
        choices = envelope["choices"]
        if not isinstance(choices, list) or len(choices) != 1:
            raise ValueError
        choice = choices[0]
        message = choice["message"]
        stage = "finish_other"
        if choice["finish_reason"] != "stop":
            if choice["finish_reason"] == "length":
                stage = "finish_length"
            raise ValueError
        stage = "role"
        if message["role"] != "assistant":
            raise ValueError
        stage = "tools"
        if message.get("tool_calls") is not None or message.get("function_call") is not None:
            raise ValueError
        stage = "content_size"
        content = message["content"]
        if not isinstance(content, str) or not 1 <= len(content) <= _MAX_CONTENT_CHARACTERS:
            raise ValueError
        stage = "content_json"
        result = json.loads(content, parse_constant=_reject_json_constant)
        stage = "object_shape"
        if not isinstance(result, dict):
            raise ValueError
        json.dumps(result, allow_nan=False)
        deadline.check()
        return result
    except (ValueError, TypeError, KeyError, IndexError, AttributeError, RecursionError):
        _LOGGER.warning("Catalog chat rejected provider response at %s.", stage)
        raise ChatProviderError("Invalid assistant response.", 502) from None


async def _request_provider_bytes(
    api_key: str,
    system_content: str,
    user_content: str,
    response_format: dict[str, object],
    deadline: ChatDeadline,
) -> bytes:
    deadline.check()
    remaining = deadline.remaining_seconds()
    try:
        async with asyncio.timeout(remaining):
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(min(20.0, remaining), connect=min(5.0, remaining)),
                follow_redirects=False,
                trust_env=False,
            ) as client:
                async with client.stream(
                    "POST",
                    _API_URL,
                    headers={
                        "Authorization": f"Bearer {api_key}",
                        "Accept": "application/json",
                    },
                    json={
                        "model": _MODEL,
                        "messages": [
                            {"role": "system", "content": system_content},
                            {"role": "user", "content": user_content},
                        ],
                        "response_format": response_format,
                        "reasoning_effort": "low",
                        "include_reasoning": False,
                        "max_completion_tokens": 2048,
                        "stream": False,
                    },
                ) as response:
                    if response.status_code == 429:
                        raise ChatProviderError(
                            "The catalog assistant has reached its usage limit. Please try again later.",
                            429,
                        )
                    if response.status_code != 200:
                        upstream_status = response.status_code
                        if type(upstream_status) is not int or not 100 <= upstream_status <= 599:
                            upstream_status = 0
                        _LOGGER.warning("Catalog chat provider failure reason=upstream_http status=%s", upstream_status)
                        raise ChatProviderError("The catalog assistant is temporarily unavailable.")
                    raw = bytearray()
                    async for chunk in response.aiter_bytes(chunk_size=8192):
                        if len(raw) + len(chunk) > _MAX_RESPONSE_BYTES:
                            _LOGGER.warning("Catalog chat rejected provider response at %s.", "body_size")
                            raise ChatProviderError("Invalid assistant response.", 502)
                        raw.extend(chunk)
            return bytes(raw)
    except TimeoutError:
        raise ChatDeadlineExceeded("The catalog assistant took too long to respond.") from None