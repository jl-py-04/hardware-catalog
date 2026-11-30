"""Bounded authentication HTTP behavior with synthetic modules and fake services."""

import asyncio
from collections import Counter
from datetime import datetime, timezone
import importlib.util
import json
import os
from pathlib import Path
import stat
import sys
from threading import Event, Lock
from types import ModuleType, SimpleNamespace

from fastapi import FastAPI
import httpx
import pytest

from auth_limits import AuthRequestLimiter
from auth_models import UserPublic


PROJECT_ROOT = Path(__file__).absolute().parents[1]
PASSWORD = "Synthetic password for route tests 2026!"
SENSITIVE = "SYNTHETIC_DETAIL_MUST_NOT_BE_RETURNED"


def checked_route_source():
    path = PROJECT_ROOT / "auth_routes.py"
    if any(part.lower().startswith(".env") or part.lower().endswith(".env") or ".env." in part.lower() for part in path.parts):
        raise RuntimeError("Environment paths excluded before metadata")
    for item in (*reversed(path.parents), path):
        info = item.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
            raise RuntimeError("Reparse point excluded")
    return path


@pytest.fixture
def auth_app(monkeypatch):
    state = SimpleNamespace(now=0.0, calls=Counter(), errors={}, login_allowed=True,
                            last_login_name=None, create_hook=None)

    def user(username="test_member"):
        return UserPublic(id=7, username=username, is_active=True, is_admin=False,
                          created_at=datetime(2026, 11, 29, tzinfo=timezone.utc))

    config = ModuleType("auth_config")
    config.get_jwt_secret_key = lambda: "synthetic-test-signing-key-" + "x" * 40
    dependencies = ModuleType("auth_dependencies")
    dependencies.get_current_user = lambda: user()
    service = ModuleType("auth_service")
    for name in ("AccountDeletionNotAllowedError", "InvalidCurrentPasswordError", "UsernameAlreadyExistsError"):
        setattr(service, name, type(name, (Exception,), {}))

    def fail_if_requested(action):
        error = state.errors.get(action)
        if error is not None:
            raise error

    def create_user(data):
        state.calls["register"] += 1
        fail_if_requested("register")
        if state.create_hook is not None:
            state.create_hook(data)
        return user(data.username)

    def authenticate_user(username, password):
        state.calls["login"] += 1
        state.last_login_name = username
        fail_if_requested("login")
        return user(username) if state.login_allowed and password == PASSWORD else None

    def delete_own_account(user_id, password):
        state.calls["delete"] += 1
        fail_if_requested("delete")
        assert user_id == 7 and password == PASSWORD

    service.create_user = create_user
    service.authenticate_user = authenticate_user
    service.delete_own_account = delete_own_account
    tokens = ModuleType("auth_tokens")
    tokens.create_access_token = lambda user_id, key: "synthetic-access-token"
    # Injection precedes loading the route source, so no private configuration
    # or real service/token/dependency module can be imported accidentally.
    for name, module in (("auth_config", config), ("auth_dependencies", dependencies),
                         ("auth_service", service), ("auth_tokens", tokens)):
        monkeypatch.setitem(sys.modules, name, module)
    spec = importlib.util.spec_from_file_location("isolated_auth_routes_for_tests", checked_route_source())
    routes = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, spec.name, routes)
    spec.loader.exec_module(routes)
    routes.auth_limiter = AuthRequestLimiter(lambda: state.now)
    app = FastAPI()
    app.include_router(routes.router)
    state.routes, state.app, state.service = routes, app, service
    return state


def request(state, method, path, **kwargs):
    async def send():
        transport = httpx.ASGITransport(app=state.app, raise_app_exceptions=False)
        async with httpx.AsyncClient(transport=transport, base_url="http://auth.test") as client:
            return await client.request(method, path, **kwargs)
    return asyncio.run(send())


def payload(action):
    if action == "login":
        return {"data": {"username": "test_member", "password": PASSWORD}}
    if action == "delete":
        return {"json": {"current_password": PASSWORD, "confirmation": "DELETE"}}
    return {"json": {"username": "test_member", "password": PASSWORD}}


def action_request(state, action):
    return request(state, "DELETE" if action == "delete" else "POST",
                   "/auth/me" if action == "delete" else "/auth/" + action,
                   **payload(action))


def safe_response(response, status):
    assert response.status_code == status
    assert response.headers["cache-control"] == "no-store"
    assert PASSWORD not in response.text and SENSITIVE not in response.text


def test_json_registration_replays_bounded_body(auth_app):
    response = action_request(auth_app, "register")
    safe_response(response, 201)
    assert response.json()["username"] == "test_member"
    assert "password" not in response.json() and "password_hash" not in response.json()
    assert auth_app.calls == {"register": 1} and auth_app.routes.auth_limiter._active == 0


@pytest.mark.parametrize("encoding", ["form", "multipart"])
def test_login_replays_bounded_form_body(auth_app, encoding):
    fields = {"username": " TeSt_MeMbEr ", "password": PASSWORD}
    options = {"data": fields} if encoding == "form" else {
        "files": {key: (None, value) for key, value in fields.items()}
    }
    response = request(auth_app, "POST", "/auth/login", **options)
    safe_response(response, 200)
    assert response.json() == {"access_token": "synthetic-access-token", "token_type": "bearer"}
    assert auth_app.last_login_name == "test_member" and auth_app.calls == {"login": 1}


def test_valid_delete_replays_json_and_releases_permit(auth_app):
    response = action_request(auth_app, "delete")
    safe_response(response, 204)
    assert response.content == b"" and auth_app.calls == {"delete": 1}
    assert auth_app.routes.auth_limiter._active == 0


@pytest.mark.parametrize(("action", "status"), [("login", 401), ("register", 409), ("delete", 400)])
def test_known_failures_have_safe_errors_and_no_store(auth_app, action, status):
    if action == "login":
        auth_app.login_allowed = False
    elif action == "register":
        auth_app.errors[action] = auth_app.service.UsernameAlreadyExistsError(SENSITIVE)
    else:
        auth_app.errors[action] = auth_app.service.InvalidCurrentPasswordError(SENSITIVE)
    response = action_request(auth_app, action)
    safe_response(response, status)
    assert set(response.json()) == {"detail"}
    assert auth_app.routes.auth_limiter._active == 0
    if action == "login":
        assert response.headers["www-authenticate"] == "Bearer"


def test_validation_never_echoes_input_or_context(auth_app):
    response = request(auth_app, "POST", "/auth/register",
                       json={"username": "INVALID!", "password": SENSITIVE})
    safe_response(response, 422)
    assert all(set(issue) == {"loc", "msg", "type"} for issue in response.json()["detail"])
    assert auth_app.calls == {}


def test_sixth_normalized_name_attempt_is_limited_before_service(auth_app):
    auth_app.login_allowed = False
    for _ in range(5):
        safe_response(action_request(auth_app, "login"), 401)
    response = request(auth_app, "POST", "/auth/login",
                       data={"username": " TEST_MEMBER ", "password": PASSWORD})
    safe_response(response, 429)
    assert response.headers["retry-after"] == "60" and auth_app.calls["login"] == 5
    auth_app.now = 59.1
    response = action_request(auth_app, "login")
    safe_response(response, 429)
    assert response.headers["retry-after"] == "1"
    auth_app.now = 60
    safe_response(action_request(auth_app, "login"), 401)
    assert auth_app.calls["login"] == 6


def test_global_registration_budget_rejects_before_reading_body(auth_app):
    for _ in range(10):
        safe_response(action_request(auth_app, "register"), 201)
    reads = []
    async def unread_body():
        reads.append(True)
        yield b"invalid-json"
    response = request(auth_app, "POST", "/auth/register", content=unread_body(),
                       headers={"Content-Type": "application/json"})
    safe_response(response, 429)
    assert response.headers["retry-after"] == "60"
    assert reads == [] and auth_app.calls["register"] == 10


def test_exact_body_limit_is_accepted(auth_app):
    body = json.dumps({"username": "test_member", "password": PASSWORD}).encode()
    body += b" " * (16384 - len(body))
    safe_response(request(auth_app, "POST", "/auth/register", content=body,
                          headers={"Content-Type": "application/json"}), 201)
    assert auth_app.calls["register"] == 1


@pytest.mark.parametrize("declared_length", [None, "1"])
def test_body_over_limit_is_rejected_even_with_false_length(auth_app, declared_length):
    headers = {"Content-Type": "application/json"}
    if declared_length is not None:
        headers["Content-Length"] = declared_length
    response = request(auth_app, "POST", "/auth/register", content=b"x" * 16385, headers=headers)
    safe_response(response, 413)
    assert auth_app.calls == {}


@pytest.mark.parametrize(("path", "headers"), [
    ("/auth/register", {"Content-Type": "application/x-www-form-urlencoded"}),
    ("/auth/login", {"Content-Type": "application/json"}),
    ("/auth/register", {"Content-Type": "application/json", "Content-Encoding": "gzip"}),
])
def test_unsupported_format_or_encoding_is_rejected(auth_app, path, headers):
    safe_response(request(auth_app, "POST", path, content=b"{}", headers=headers), 415)
    assert auth_app.calls == {}


@pytest.mark.parametrize("declared_length", ["-1", "not-a-number"])
def test_invalid_declared_length_is_safe(auth_app, declared_length):
    response = request(auth_app, "POST", "/auth/register", content=b"{}",
                       headers={"Content-Type": "application/json", "Content-Length": declared_length})
    safe_response(response, 400)
    assert auth_app.calls == {}


def test_slow_body_has_total_read_deadline(auth_app, monkeypatch):
    monkeypatch.setattr(auth_app.routes, "AUTH_BODY_SECONDS", 0.01)
    async def slow_body():
        yield b"{"
        await asyncio.sleep(0.05)
        yield b"}"
    response = request(auth_app, "POST", "/auth/register", content=slow_body(),
                       headers={"Content-Type": "application/json"})
    safe_response(response, 408)
    assert auth_app.calls == {} and auth_app.routes.auth_limiter._active == 0


def test_current_user_get_is_ungated_by_password_budgets(auth_app):
    for operation, limit in (("login", 30), ("register", 10), ("delete", 10)):
        for _ in range(limit):
            auth_app.routes.auth_limiter.admit_request(operation)
    for _ in range(3):
        safe_response(request(auth_app, "GET", "/auth/me"), 200)
    assert auth_app.calls == {} and auth_app.routes.auth_limiter._active == 0


@pytest.mark.parametrize("action", ["register", "login", "delete"])
def test_unexpected_service_failure_is_safe_and_releases_work(auth_app, caplog, action):
    auth_app.errors[action] = RuntimeError(SENSITIVE)
    response = action_request(auth_app, action)
    safe_response(response, 503)
    assert response.json() == {"detail": "Authentication service is unavailable."}
    assert auth_app.routes.auth_limiter._active == 0
    assert SENSITIVE not in caplog.text and PASSWORD not in caplog.text
    del auth_app.errors[action]
    safe_response(action_request(auth_app, action), {"register": 201, "login": 200, "delete": 204}[action])
    assert auth_app.routes.auth_limiter._active == 0


def test_cancelled_http_task_does_not_release_running_sync_password_work(auth_app):
    release, started, lock = Event(), Event(), Lock()
    worker_count = 0
    def held_create(data):
        nonlocal worker_count
        with lock:
            worker_count += 1
            if worker_count == 2:
                started.set()
        if not release.wait(timeout=2):
            raise RuntimeError("Synthetic worker release timed out")
    auth_app.create_hook = held_create

    async def scenario():
        transport = httpx.ASGITransport(app=auth_app.app, raise_app_exceptions=False)
        async with httpx.AsyncClient(transport=transport, base_url="http://auth.test") as client:
            tasks = [asyncio.create_task(client.post("/auth/register", json={"username": "worker_" + str(index), "password": PASSWORD})) for index in range(2)]
            try:
                assert await asyncio.to_thread(started.wait, 1)
                tasks[0].cancel()
                await asyncio.sleep(0)
                assert auth_app.routes.auth_limiter._active == 2
                response = await client.post("/auth/register", **payload("register"))
                safe_response(response, 429)
                assert response.headers["retry-after"] == "1"
                assert worker_count == 2
            finally:
                release.set()
                await asyncio.gather(*tasks, return_exceptions=True)
            deadline = asyncio.get_running_loop().time() + 0.5
            while auth_app.routes.auth_limiter._active and asyncio.get_running_loop().time() < deadline:
                await asyncio.sleep(0.001)
            assert auth_app.routes.auth_limiter._active == 0
    asyncio.run(scenario())