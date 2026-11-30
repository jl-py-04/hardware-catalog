"""Test chat provider failures and grounded answers without live services."""

import asyncio
import builtins
import json
from pathlib import Path
import stat
from types import ModuleType, SimpleNamespace

import httpx
import pytest

import catalog_chat_deadline as deadlines
import catalog_chat_models as models


PRIVATE_MARKER = "SYNTHETIC_PRIVATE_PROVIDER_VALUE"
TEST_API_KEY = "test-only-provider-key"


def load_chat_module(name, replacements):
    """Replace private/network boundaries only inside a fresh test module."""
    assert name in {"catalog_chat_provider", "catalog_chat_service"}
    original_import = builtins.__import__

    def isolated_import(import_name, globals=None, locals=None, fromlist=(), level=0):
        if level:
            raise ImportError("Relative imports are not supported in this test.")
        if import_name in replacements:
            return replacements[import_name]
        if import_name not in {"asyncio", "json", "logging", "typing", "pydantic"}:
            raise ImportError(f"Unreviewed chat dependency: {import_name}")
        return original_import(import_name, globals, locals, fromlist, level)

    source_path = Path(__file__).absolute().parents[1] / f"{name}.py"
    if any(part.lower().startswith(".env") or part.lower().endswith(".env")
           or ".env." in part.lower() for part in source_path.parts):
        raise RuntimeError("Environment paths excluded before metadata")
    for item in (*reversed(source_path.parents), source_path):
        info = item.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
            raise RuntimeError("Reparse point excluded")
    module = ModuleType(f"isolated_{name}")
    module.__dict__["__builtins__"] = {
        **vars(builtins), "__import__": isolated_import
    }
    exec(compile(source_path.read_text(encoding="utf-8"), str(source_path), "exec"), module.__dict__)
    return module


def envelope(content, *, tools=None, padding=None):
    message = {"role": "assistant", "content": content if isinstance(content, str) else json.dumps(content)}
    if tools is not None:
        message["tool_calls"] = tools
    body = {"choices": [{"finish_reason": "stop", "message": message}]}
    if padding is not None:
        body["padding"] = padding
    return json.dumps(body).encode("utf-8")


@pytest.fixture
def provider():
    state = SimpleNamespace(
        settings={"CATALOG_CHAT_ENABLED": "true", "GROQ_API_KEY": TEST_API_KEY},
        status=200, body=envelope({"ok": True}), failure=None, requests=[], options=[],
    )

    def upstream(request):
        state.requests.append(request)
        if state.failure is not None:
            raise state.failure
        return httpx.Response(state.status, content=state.body)

    def make_client(**options):
        state.options.append(options)
        assert options.get("trust_env") is False
        return httpx.AsyncClient(transport=httpx.MockTransport(upstream), **options)

    fake_http = SimpleNamespace(
        AsyncClient=make_client, Timeout=httpx.Timeout,
        TimeoutException=httpx.TimeoutException, HTTPError=httpx.HTTPError,
    )
    fake_os = SimpleNamespace(getenv=lambda name, default=None: state.settings.get(name, default))
    module = load_chat_module("catalog_chat_provider", {
        "os": fake_os, "httpx": fake_http, "catalog_chat_deadline": deadlines,
    })
    return SimpleNamespace(module=module, state=state)


def search_plan(**overrides):
    return {"searches": [{
        "resource": "gpus", "manufacturer": None, "model": None,
        "min_price": None, "max_price": None, "in_stock_only": False,
        "item_ids": [], "limit": 5, **overrides,
    }]}


def catalog_product():
    return models.CatalogSearchResult(
        resource="gpus", id=3, category="Test category",
        manufacturer="Catalog vendor", model="Catalog GPU", price=100.0,
        stock=2, specifications={"vram_gb": 12},
    )


@pytest.fixture
def service(provider):
    state = SimpleNamespace(responses=[], provider_calls=[], search_calls=[], products=[])

    def request_json(_prompt, payload, **options):
        state.provider_calls.append((payload, options))
        assert state.responses, "An unexpected extra provider call occurred."
        return state.responses.pop(0)

    def search_catalog(request, *, deadline=None):
        state.search_calls.append(request)
        return state.products

    class SearchError(RuntimeError):
        pass

    replacements = {
        "catalog_chat_deadline": deadlines,
        "catalog_chat_models": models,
        "catalog_chat_provider": SimpleNamespace(
            ChatProviderError=provider.module.ChatProviderError, request_chat_json=request_json,
        ),
        "catalog_chat_search": SimpleNamespace(CatalogSearchError=SearchError, search_catalog=search_catalog),
    }
    module = load_chat_module("catalog_chat_service", replacements)
    return SimpleNamespace(module=module, state=state)


def test_valid_provider_json_uses_bounded_mock_transport(provider):
    result = provider.module.request_chat_json("Test system prompt", {"question": "Show GPUs."})
    assert result == {"ok": True}
    assert len(provider.state.requests) == 1
    request = provider.state.requests[0]
    assert request.method == "POST"
    assert str(request.url) == "https://api.groq.com/openai/v1/chat/completions"
    assert request.headers["authorization"] == f"Bearer {TEST_API_KEY}"
    options = provider.state.options[0]
    assert options["trust_env"] is False
    assert options["follow_redirects"] is False
    assert options["timeout"].connect == 5.0
    assert options["timeout"].read == 20.0


def test_disabled_chat_stops_before_constructing_http_client(provider):
    provider.state.settings["CATALOG_CHAT_ENABLED"] = "false"
    with pytest.raises(provider.module.ChatProviderError) as error:
        provider.module.request_chat_json("Test prompt", {})
    assert error.value.status_code == 503
    assert provider.state.options == []
    assert provider.state.requests == []


@pytest.mark.parametrize("upstream_status,expected_status", [(429, 429), (503, 503)])
def test_upstream_errors_keep_safe_status_and_message(provider, caplog, upstream_status, expected_status):
    provider.state.status = upstream_status
    provider.state.body = PRIVATE_MARKER.encode("utf-8")
    with pytest.raises(provider.module.ChatProviderError) as error:
        provider.module.request_chat_json("Test prompt", {})
    assert error.value.status_code == expected_status
    assert PRIVATE_MARKER not in error.value.message
    assert PRIVATE_MARKER not in caplog.text


def test_provider_timeout_is_reported_as_504(provider):
    provider.state.failure = httpx.ReadTimeout(PRIVATE_MARKER)
    with pytest.raises(provider.module.ChatProviderError) as error:
        provider.module.request_chat_json("Test prompt", {})
    assert error.value.status_code == 504
    assert PRIVATE_MARKER not in error.value.message


@pytest.mark.parametrize("kind", ["envelope-json", "content-json", "tool-call"])
def test_invalid_provider_response_is_rejected(provider, kind):
    if kind == "envelope-json":
        provider.state.body = PRIVATE_MARKER.encode("utf-8")
    elif kind == "content-json":
        provider.state.body = envelope(PRIVATE_MARKER)
    else:
        provider.state.body = envelope({"ok": True}, tools=[{"id": "test-tool"}])
    with pytest.raises(provider.module.ChatProviderError) as error:
        provider.module.request_chat_json("Test prompt", {})
    assert error.value.status_code == 502
    assert PRIVATE_MARKER not in error.value.message


def test_oversized_valid_provider_envelope_is_rejected(provider):
    provider.state.body = envelope({"ok": True}, padding="x" * 64_000)
    assert len(provider.state.body) > 64_000
    with pytest.raises(provider.module.ChatProviderError) as error:
        provider.module.request_chat_json("Test prompt", {})
    assert error.value.status_code == 502


@pytest.mark.parametrize("invalid_filter", [{"item_ids": None}, {"resource": "not-a-category"}])
def test_invalid_search_plan_stops_before_catalog_lookup(service, invalid_filter):
    service.state.responses = [search_plan(**invalid_filter)]
    with pytest.raises(service.module.ChatServiceError) as error:
        service.module.answer_catalog_question(models.ChatRequest(message="Show GPUs."))
    assert error.value.status_code == 502
    assert service.state.search_calls == []
    assert len(service.state.provider_calls) == 1


@pytest.mark.parametrize("kind", ["empty-plan", "no-matches"])
def test_missing_product_evidence_avoids_an_answer_request(service, kind):
    service.state.responses = [{"searches": []} if kind == "empty-plan" else search_plan()]
    result = service.module.answer_catalog_question(models.ChatRequest(message="Show GPUs."))
    assert result.answer
    assert result.sources == []
    assert len(service.state.search_calls) == (0 if kind == "empty-plan" else 1)
    assert len(service.state.provider_calls) == 1


@pytest.mark.parametrize("kind", ["unselected", "duplicate"])
def test_unverified_product_references_are_rejected(service, kind):
    service.state.products = [catalog_product()]
    references = [{"resource": "gpus", "id": 999}] if kind == "unselected" else [{"resource": "gpus", "id": 3}] * 2
    service.state.responses = [search_plan(), {"answer": "Test catalog answer.", "references": references}]
    with pytest.raises(service.module.ChatServiceError) as error:
        service.module.answer_catalog_question(models.ChatRequest(message="Show GPUs."))
    assert error.value.status_code == 502
    assert len(service.state.search_calls) == 1
    assert len(service.state.provider_calls) == 2


def test_grounded_sources_use_verified_catalog_identity(service):
    product = catalog_product()
    service.state.products = [product]
    service.state.responses = [
        search_plan(),
        {"answer": "A grounded catalog answer.", "references": [{"resource": "gpus", "id": 3}]},
    ]
    result = service.module.answer_catalog_question(models.ChatRequest(message="Show GPUs."))
    assert result.answer == "A grounded catalog answer."
    assert len(result.sources) == 1
    source = result.sources[0]
    assert (source.resource, source.id, source.manufacturer, source.model) == (
        product.resource, product.id, product.manufacturer, product.model,
    )
    assert len(service.state.search_calls) == 1
    assert len(service.state.provider_calls) == 2
    assert service.state.provider_calls[1][0]["products"][0]["id"] == product.id