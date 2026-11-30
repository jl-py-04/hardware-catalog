"""Test safe validation responses on a synthetic FastAPI app."""

import asyncio

from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
import httpx
import pytest

from api_errors import request_validation_error_handler
from cpu_models import CPUCreate


PRIVATE_MARKER = "SYNTHETIC_PRIVATE_INPUT_NEVER_ECHO_THIS"
CPU_DATA = {
    "category": "Test CPU",
    "manufacturer": "Test vendor",
    "model": "Test model",
    "price": 125.5,
    "stock": 3,
}
SAFE_DETAIL = {
    "detail": [
        {
            "loc": ["request"],
            "msg": "Invalid request data.",
            "type": "value_error",
        }
    ]
}
CUSTOM_DETAIL = [
    {
        "loc": ["body", "password"],
        "msg": "Existing custom validation.",
        "type": "value_error",
    }
]


@pytest.fixture
def api():
    """Use local probe routes and record entry into validated handlers."""
    app = FastAPI(debug=False, docs_url=None, redoc_url=None, openapi_url=None)
    app.add_exception_handler(RequestValidationError, request_validation_error_handler)
    handler_entries = []

    @app.post("/create-probe", status_code=201)
    def create(payload: CPUCreate):
        handler_entries.append("create")
        return {"accepted": True}

    @app.get("/query-probe")
    def query(count: int):
        handler_entries.append("query")
        return {"count": count}

    @app.get("/path-probe/{item_id}")
    def path(item_id: int):
        handler_entries.append("path")
        return {"item_id": item_id}

    @app.get("/custom-route-error")
    def custom_route_error():
        raise HTTPException(
            status_code=422,
            detail=CUSTOM_DETAIL,
            headers={"Cache-Control": "no-store", "X-Existing-Route": "preserved"},
        )

    @app.get("/unexpected-server-error")
    def unexpected_server_error():
        raise RuntimeError(PRIVATE_MARKER)

    return app, handler_entries


def make_request(app, method, url, **kwargs):
    """Send a request directly to the test app without starting a server."""
    async def send():
        transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
        async with httpx.AsyncClient(
            transport=transport,
            base_url="http://testserver",
            trust_env=False,
        ) as client:
            return await client.request(method, url, **kwargs)

    return asyncio.run(send())


@pytest.mark.parametrize(
    "method,url,kwargs",
    [
        pytest.param(
            "POST", "/create-probe",
            {
                "content": (
                    '{"category":"Test CPU","manufacturer":"Test vendor",'
                    '"model":"Test model","price":1e999,"stock":3}'
                ),
                "headers": {"Content-Type": "application/json"},
            },
            id="overflow-price",
        ),
        pytest.param(
            "POST", "/create-probe",
            {"json": {**CPU_DATA, "price": PRIVATE_MARKER}},
            id="invalid-body",
        ),
        pytest.param(
            "POST", "/create-probe",
            {
                "content": '{"password":"' + PRIVATE_MARKER + '"',
                "headers": {"Content-Type": "application/json"},
            },
            id="malformed-json",
        ),
        pytest.param(
            "GET", "/query-probe", {"params": {"count": PRIVATE_MARKER}},
            id="invalid-query",
        ),
        pytest.param(
            "GET", "/path-probe/" + PRIVATE_MARKER, {}, id="invalid-path",
        ),
    ],
)
def test_invalid_request_has_safe_response_without_handler_entry(api, method, url, kwargs):
    app, handler_entries = api
    response = make_request(app, method, url, **kwargs)
    assert response.status_code == 422
    assert response.headers["content-type"].startswith("application/json")
    assert response.headers["cache-control"] == "no-store"
    assert response.json() == SAFE_DETAIL
    assert PRIVATE_MARKER not in response.text
    assert handler_entries == []


def test_valid_request_keeps_its_success_response(api):
    app, handler_entries = api
    response = make_request(app, "POST", "/create-probe", json=CPU_DATA)
    assert response.status_code == 201
    assert response.json() == {"accepted": True}
    assert handler_entries == ["create"]


def test_existing_http_exception_is_preserved(api):
    app, handler_entries = api
    response = make_request(app, "GET", "/custom-route-error")
    assert response.status_code == 422
    assert response.json() == {"detail": CUSTOM_DETAIL}
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["x-existing-route"] == "preserved"
    assert handler_entries == []


def test_unexpected_failure_remains_a_server_error(api):
    app, handler_entries = api
    response = make_request(app, "GET", "/unexpected-server-error")
    assert response.status_code == 500
    assert PRIVATE_MARKER not in response.text
    assert handler_entries == []