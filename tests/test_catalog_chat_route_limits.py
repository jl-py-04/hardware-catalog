"""Test process-local chat quotas and timed HTTP waits with fake services."""

import asyncio
from collections import Counter
import importlib.util
from pathlib import Path
import stat
import sys
from threading import Barrier, Event, Lock, Thread
from time import monotonic
from types import ModuleType, SimpleNamespace

from fastapi import FastAPI
import httpx
import pytest

from catalog_chat_deadline import ChatDeadline, ChatDeadlineExceeded
from catalog_chat_limits import ChatRequestLimiter
from catalog_chat_models import ChatResponse


PROJECT_ROOT = Path(__file__).absolute().parents[1]
PRIVATE_MARKER = "SYNTHETIC_CHAT_DETAIL_MUST_NOT_BE_RETURNED"


class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


def checked_route_source():
    path = PROJECT_ROOT / "catalog_chat_routes.py"
    if any(part.lower().startswith(".env") or part.lower().endswith(".env")
           or ".env." in part.lower() for part in path.parts):
        raise RuntimeError("Environment paths excluded before metadata")
    for item in (*reversed(path.parents), path):
        info = item.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
            raise RuntimeError("Reparse point excluded")
    return path


@pytest.fixture
def chat_app(monkeypatch):
    state = SimpleNamespace(clock=Clock(), calls=[], hook=None, error=None)
    service = ModuleType("catalog_chat_service")

    class ServiceError(RuntimeError):
        def __init__(self, message, status_code=503):
            super().__init__(message)
            self.status_code = status_code

    def answer(data, *, deadline):
        state.calls.append((data, deadline))
        if state.error is not None:
            raise state.error
        if state.hook is not None:
            state.hook(data, deadline)
        return ChatResponse(answer="Synthetic catalog answer.", sources=[])

    service.ChatServiceError = ServiceError
    service.answer_catalog_question = answer
    # This replacement is installed before loading routes. No real service,
    # provider, database module or private configuration can be imported.
    monkeypatch.setitem(sys.modules, "catalog_chat_service", service)
    spec = importlib.util.spec_from_file_location("isolated_chat_routes_for_tests", checked_route_source())
    routes = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, spec.name, routes)
    spec.loader.exec_module(routes)
    routes._LIMITER = ChatRequestLimiter(state.clock)
    app = FastAPI()
    app.include_router(routes.router)
    state.app, state.routes, state.service = app, routes, service

    def set_budget(seconds):
        monkeypatch.setattr(routes.ChatDeadline, "start", classmethod(lambda cls: cls(monotonic() + seconds)))

    state.set_budget = set_budget
    return state


def request(state, **kwargs):
    async def send():
        transport = httpx.ASGITransport(app=state.app, raise_app_exceptions=False)
        async with httpx.AsyncClient(transport=transport, base_url="http://chat.test") as client:
            return await client.post("/chat", **kwargs)
    return asyncio.run(send())


def safe_response(response, status):
    assert response.status_code == status
    assert response.headers["cache-control"] == "no-store"
    assert PRIVATE_MARKER not in response.text


def test_minute_quota_retries_round_up_and_expire_at_boundary():
    clock = Clock()
    limiter = ChatRequestLimiter(clock)
    assert [limiter.admit_request() for _ in range(5)] == [None] * 5
    assert limiter.admit_request() == 60
    clock.now = 0.1
    assert limiter.admit_request() == 60
    clock.now = 59.1
    assert limiter.admit_request() == 1
    clock.now = 60
    assert limiter.admit_request() is None
    assert len(limiter._attempts) == 6


def test_rolling_day_quota_is_bounded_and_restart_has_fresh_state():
    clock = Clock()
    limiter = ChatRequestLimiter(clock)
    for batch in range(20):
        clock.now = batch * 60
        assert [limiter.admit_request() for _ in range(5)] == [None] * 5
    clock.now = 1199
    assert limiter.admit_request() == 85_201
    for _ in range(100):
        assert limiter.admit_request() == 85_201
    assert len(limiter._attempts) == 100
    clock.now = 86_399.1
    assert limiter.admit_request() == 1
    clock.now = 86_400
    assert limiter.admit_request() is None
    assert len(limiter._attempts) == 96
    restarted = ChatRequestLimiter(clock)
    assert [restarted.admit_request() for _ in range(5)] == [None] * 5


def test_work_slots_release_exactly_once():
    limiter = ChatRequestLimiter(Clock())
    assert limiter.start_work() and limiter.start_work()
    assert not limiter.start_work()
    limiter.finish_work()
    assert limiter.start_work()
    limiter.finish_work()
    limiter.finish_work()
    assert limiter._active == 0
    with pytest.raises(RuntimeError, match="permit imbalance"):
        limiter.finish_work()
    assert limiter._active == 0


def test_simultaneous_quota_admission_is_atomic():
    limiter = ChatRequestLimiter(Clock())
    barrier, lock, counts, errors = Barrier(21), Lock(), Counter(), []

    def worker():
        try:
            barrier.wait(timeout=5)
            retry = limiter.admit_request()
            with lock:
                counts["allowed" if retry is None else "denied"] += 1
        except Exception as error:
            with lock:
                errors.append(type(error).__name__)

    threads = [Thread(target=worker, daemon=True) for _ in range(20)]
    for thread in threads:
        thread.start()
    barrier.wait(timeout=5)
    for thread in threads:
        thread.join(timeout=5)
    assert not any(thread.is_alive() for thread in threads)
    assert errors == [] and counts == {"allowed": 5, "denied": 15}
    assert len(limiter._attempts) == 5


def test_success_uses_deadline_created_before_body_and_cleans_task_reference(chat_app, monkeypatch):
    deadline = ChatDeadline(monotonic() + 1)
    monkeypatch.setattr(chat_app.routes.ChatDeadline, "start", classmethod(lambda cls: deadline))
    remaining = []
    chat_app.hook = lambda data, received: remaining.append(received.remaining_seconds())

    async def body():
        yield b'{"message":'
        await asyncio.sleep(0.02)
        yield b'"Show GPUs."}'

    response = request(chat_app, content=body(), headers={"Content-Type": "application/json"})
    safe_response(response, 200)
    assert response.json() == {"answer": "Synthetic catalog answer.", "sources": []}
    assert chat_app.calls[0][1] is deadline
    assert 0 < remaining[0] < 0.99
    assert chat_app.routes._LIMITER._active == 0 and not chat_app.routes._PENDING_WORK


def test_sixth_attempt_rejects_before_body_even_with_forwarded_ip(chat_app):
    for _ in range(5):
        safe_response(request(chat_app, json={"message": "Show GPUs."}), 200)
    reads = []

    async def body():
        reads.append(True)
        yield b"invalid-json"

    response = request(chat_app, content=body(), headers={
        "Content-Type": "application/json", "X-Forwarded-For": "192.0.2.77",
    })
    safe_response(response, 429)
    assert response.headers["retry-after"] == "60"
    assert reads == [] and len(chat_app.calls) == 5


@pytest.mark.parametrize("declared_length", [None, "1"])
def test_streamed_body_over_limit_is_rejected(chat_app, declared_length):
    headers = {"Content-Type": "application/json"}
    if declared_length is not None:
        headers["Content-Length"] = declared_length
    response = request(chat_app, content=b"x" * 40_001, headers=headers)
    safe_response(response, 413)
    assert chat_app.calls == []


@pytest.mark.parametrize("length", ["-1", "not-a-number"])
def test_invalid_content_length_is_safe(chat_app, length):
    response = request(chat_app, content=b"{}", headers={
        "Content-Type": "application/json", "Content-Length": length,
    })
    safe_response(response, 400)
    assert chat_app.calls == []


@pytest.mark.parametrize("headers", [
    {"Content-Type": "text/plain"},
    {"Content-Type": "application/json", "Content-Encoding": "gzip"},
])
def test_unsupported_encoding_or_content_type_is_safe(chat_app, headers):
    safe_response(request(chat_app, content=PRIVATE_MARKER.encode(), headers=headers), 415)
    assert chat_app.calls == []


def test_invalid_chat_model_has_fixed_error_without_input(chat_app):
    response = request(chat_app, json={"message": "", "extra": PRIVATE_MARKER})
    safe_response(response, 422)
    assert response.json() == {"detail": "Please check your message and chat history."}
    assert chat_app.calls == []


def test_body_arrival_timeout_remains_408(chat_app, monkeypatch):
    monkeypatch.setattr(chat_app.routes, "_BODY_TIMEOUT_SECONDS", 0.01)
    chat_app.set_budget(0.5)

    async def body():
        yield b"{"
        await asyncio.sleep(0.05)
        yield b"}"

    safe_response(request(chat_app, content=body(), headers={"Content-Type": "application/json"}), 408)
    assert chat_app.calls == [] and chat_app.routes._LIMITER._active == 0


def test_total_deadline_also_covers_body_arrival(chat_app):
    chat_app.set_budget(0.01)

    async def body():
        yield b"{"
        await asyncio.sleep(0.05)
        yield b"}"

    safe_response(request(chat_app, content=body(), headers={"Content-Type": "application/json"}), 504)
    assert chat_app.calls == [] and chat_app.routes._LIMITER._active == 0


def test_interrupted_body_has_safe_400_without_starting_work(chat_app):
    async def body():
        yield b"{"
        raise chat_app.routes.ClientDisconnect()

    safe_response(request(chat_app, content=body(), headers={"Content-Type": "application/json"}), 400)
    assert chat_app.calls == [] and chat_app.routes._LIMITER._active == 0


@pytest.mark.parametrize("kind,status", [("deadline", 504), ("provider", 503), ("unexpected", 500)])
def test_service_failures_have_fixed_safe_error_and_release_work(chat_app, kind, status):
    if kind == "deadline":
        chat_app.error = ChatDeadlineExceeded(PRIVATE_MARKER)
    elif kind == "provider":
        chat_app.error = chat_app.service.ChatServiceError(PRIVATE_MARKER, 503)
    else:
        chat_app.error = RuntimeError(PRIVATE_MARKER)
    safe_response(request(chat_app, json={"message": "Show GPUs."}), status)
    assert chat_app.routes._LIMITER._active == 0
    assert not chat_app.routes._PENDING_WORK


def test_scheduling_failure_does_not_acquire_permit_or_leave_coroutine(chat_app, monkeypatch):
    def failed_schedule(coroutine):
        raise RuntimeError(PRIVATE_MARKER)

    monkeypatch.setattr(chat_app.routes, "create_task", failed_schedule)
    safe_response(request(chat_app, json={"message": "Show GPUs."}), 500)
    assert chat_app.calls == [] and chat_app.routes._LIMITER._active == 0
    assert not chat_app.routes._PENDING_WORK


def test_expired_queued_worker_stops_before_service_or_permit(chat_app, monkeypatch):
    chat_app.set_budget(0.01)

    async def queued(function, *args):
        await asyncio.sleep(0.04)
        return function(*args)

    monkeypatch.setattr(chat_app.routes, "to_thread", queued)

    async def scenario():
        transport = httpx.ASGITransport(app=chat_app.app, raise_app_exceptions=False)
        async with httpx.AsyncClient(transport=transport, base_url="http://chat.test") as client:
            response = await client.post("/chat", json={"message": "Show GPUs."})
            safe_response(response, 504)
            assert chat_app.routes._LIMITER._active == 0
            await asyncio.gather(*list(chat_app.routes._PENDING_WORK), return_exceptions=True)
            await asyncio.sleep(0)
            assert chat_app.calls == [] and not chat_app.routes._PENDING_WORK
    asyncio.run(scenario())


@pytest.mark.parametrize("cancel_http", [False, True])
def test_timeout_or_cancel_keeps_real_workers_occupied_until_finish(chat_app, cancel_http):
    chat_app.set_budget(5 if cancel_http else 0.15)
    release, started, lock = Event(), Event(), Lock()
    worker_count = 0

    def held_answer(data, deadline):
        nonlocal worker_count
        with lock:
            worker_count += 1
            if worker_count == 2:
                started.set()
        if not release.wait(timeout=2):
            raise RuntimeError("Synthetic chat worker release timed out")

    chat_app.hook = held_answer

    async def scenario():
        transport = httpx.ASGITransport(app=chat_app.app, raise_app_exceptions=False)
        async with httpx.AsyncClient(transport=transport, base_url="http://chat.test") as client:
            requests = [asyncio.create_task(client.post("/chat", json={"message": "Show GPUs."})) for _ in range(2)]
            try:
                assert await asyncio.to_thread(started.wait, 1)
                if cancel_http:
                    requests[0].cancel()
                    with pytest.raises(asyncio.CancelledError):
                        await requests[0]
                else:
                    responses = await asyncio.gather(*requests)
                    for response in responses:
                        safe_response(response, 504)
                assert chat_app.routes._LIMITER._active == 2
                assert len(chat_app.routes._PENDING_WORK) == 2
                response = await client.post("/chat", json={"message": "Show GPUs."})
                safe_response(response, 429)
                assert response.headers["retry-after"] == "1" and worker_count == 2
            finally:
                release.set()
                await asyncio.gather(*requests, return_exceptions=True)
                await asyncio.gather(*list(chat_app.routes._PENDING_WORK), return_exceptions=True)
                await asyncio.sleep(0)
            assert chat_app.routes._LIMITER._active == 0
            assert not chat_app.routes._PENDING_WORK
    asyncio.run(scenario())