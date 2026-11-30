"""Shared provider deadlines cancel slow mock streams and close HTTP resources."""

import asyncio
import json
from time import monotonic
from types import SimpleNamespace

import httpx
import pytest

from catalog_chat_deadline import ChatDeadline, ChatDeadlineExceeded
import catalog_chat_provider as provider


PRIVATE_MARKER = "SYNTHETIC_PROVIDER_DETAIL_MUST_NOT_ESCAPE"
TEST_API_KEY = "synthetic-provider-key-for-tests"


def envelope(content):
    return json.dumps({
        "choices": [{
            "finish_reason": "stop",
            "message": {"role": "assistant", "content": json.dumps(content)},
        }],
    }).encode()


class MockByteStream(httpx.AsyncByteStream):
    def __init__(self, chunks, delay=0.0):
        self.chunks = chunks
        self.delay = delay
        self.yielded = 0
        self.closed = False
        self.cancelled = False

    async def __aiter__(self):
        try:
            for chunk in self.chunks:
                if self.delay:
                    await asyncio.sleep(self.delay)
                self.yielded += 1
                yield chunk
        except asyncio.CancelledError:
            self.cancelled = True
            raise

    async def aclose(self):
        self.closed = True


@pytest.fixture
def upstream(monkeypatch):
    state = SimpleNamespace(
        settings={"CATALOG_CHAT_ENABLED": "true", "GROQ_API_KEY": TEST_API_KEY},
        requests=[], options=[], clients=[], stream=None, failure=None,
    )
    original_client = httpx.AsyncClient

    def handler(request):
        state.requests.append(request)
        if state.failure is not None:
            raise state.failure
        if state.stream is not None:
            return httpx.Response(200, stream=state.stream)
        return httpx.Response(200, content=envelope({"ok": True}))

    def make_client(**options):
        state.options.append(options)
        client = original_client(transport=httpx.MockTransport(handler), **options)
        state.clients.append(client)
        return client

    monkeypatch.setattr(provider, "getenv", lambda name, default="": state.settings.get(name, default))
    monkeypatch.setattr(provider.httpx, "AsyncClient", make_client)
    return state


def test_supplied_deadline_is_not_reset_and_bounds_transport_timeouts(upstream, monkeypatch):
    def forbidden_new_budget(cls):
        raise AssertionError("A supplied request budget must not be reset.")

    monkeypatch.setattr(provider.ChatDeadline, "start", classmethod(forbidden_new_budget))
    deadline = ChatDeadline(monotonic() + 0.5)
    schema = {
        "type": "object", "properties": {"ok": {"type": "boolean"}},
        "required": ["ok"], "additionalProperties": False,
    }
    result = provider.request_chat_json("Synthetic prompt", {}, response_schema=schema, deadline=deadline)
    assert result == {"ok": True}
    assert len(upstream.requests) == len(upstream.clients) == 1
    options = upstream.options[0]
    assert options["trust_env"] is False and options["follow_redirects"] is False
    assert 0 < options["timeout"].read <= 0.5
    assert 0 < options["timeout"].connect <= 0.5
    request = upstream.requests[0]
    assert request.headers["authorization"] == "Bearer " + TEST_API_KEY
    sent = json.loads(request.content)
    assert sent["response_format"]["json_schema"]["schema"] == schema
    assert upstream.clients[0].is_closed


def test_expired_shared_budget_never_constructs_a_client(upstream):
    with pytest.raises(ChatDeadlineExceeded) as caught:
        provider.request_chat_json("Synthetic prompt", {}, deadline=ChatDeadline(monotonic() - 1))
    assert str(caught.value) == "The catalog assistant took too long to respond."
    assert upstream.options == upstream.requests == []


def test_total_deadline_stops_slow_drip_and_closes_stream_and_client(upstream):
    # Every chunk arrives much faster than an inactivity timeout, while the
    # complete body would take longer than this request's remaining budget.
    upstream.stream = MockByteStream([b" " * 2048] * 40, delay=0.01)
    with pytest.raises(ChatDeadlineExceeded):
        provider.request_chat_json("Synthetic prompt", {}, deadline=ChatDeadline(monotonic() + 0.12))
    assert 0 < upstream.stream.yielded < 40
    assert upstream.stream.cancelled and upstream.stream.closed
    assert len(upstream.clients) == 1 and upstream.clients[0].is_closed


@pytest.mark.parametrize(("failure", "status"), [
    (httpx.ReadTimeout(PRIVATE_MARKER), 504),
    (httpx.ConnectError(PRIVATE_MARKER), 503),
])
def test_async_transport_failures_close_client_without_exposing_details(upstream, caplog, failure, status):
    upstream.failure = failure
    with pytest.raises(provider.ChatProviderError) as caught:
        provider.request_chat_json("Synthetic prompt", {})
    assert caught.value.status_code == status
    assert PRIVATE_MARKER not in str(caught.value) and PRIVATE_MARKER not in caplog.text
    assert len(upstream.clients) == 1 and upstream.clients[0].is_closed


def test_oversized_async_body_closes_http_resources(upstream, caplog):
    upstream.stream = MockByteStream([b"x" * 64_001])
    with pytest.raises(provider.ChatProviderError) as caught:
        provider.request_chat_json("Synthetic prompt", {})
    assert caught.value.status_code == 502
    assert "body_size" in caplog.text
    assert upstream.stream.closed and upstream.clients[0].is_closed


@pytest.mark.parametrize("settings", [
    {"CATALOG_CHAT_ENABLED": "false", "GROQ_API_KEY": TEST_API_KEY},
    {"CATALOG_CHAT_ENABLED": "true", "GROQ_API_KEY": ""},
])
def test_unconfigured_provider_stops_without_constructing_http_client(upstream, settings):
    upstream.settings = settings
    with pytest.raises(provider.ChatProviderError) as caught:
        provider.request_chat_json("Synthetic prompt", {}, deadline=ChatDeadline(monotonic() - 1))
    assert caught.value.status_code == 503
    assert upstream.options == upstream.requests == []