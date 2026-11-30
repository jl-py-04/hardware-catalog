"""Test one immutable request deadline across planner, searches and answer."""

from dataclasses import FrozenInstanceError

import pytest

import catalog_chat_deadline as deadlines
from tests.test_catalog_chat import catalog_product, provider, search_plan, service


PRIVATE_MARKER = "SYNTHETIC_DEADLINE_DETAIL_MUST_NOT_BE_RETURNED"


@pytest.fixture
def clock(monkeypatch):
    now = [0.0]
    monkeypatch.setattr(deadlines, "monotonic", lambda: now[0])
    return now


def test_one_deadline_counts_down_expires_exactly_and_cannot_be_extended(clock):
    budget = deadlines.ChatDeadline.start()
    assert budget.remaining_seconds() == 30.0
    clock[0] = 12.5
    assert budget.remaining_seconds() == 17.5
    budget.check()
    with pytest.raises(FrozenInstanceError):
        budget.expires_at = 1000.0
    clock[0] = 30.0
    with pytest.raises(deadlines.ChatDeadlineExceeded) as caught:
        budget.check()
    assert str(caught.value) == "The catalog assistant took too long to respond."
    clock[0] = 100.0
    assert budget.remaining_seconds() == 0.0


def prepare_answer(state):
    state.products = [catalog_product()]
    state.responses = [
        search_plan(),
        {"answer": "Grounded synthetic answer.", "references": [{"resource": "gpus", "id": 3}]},
    ]


def test_same_deadline_is_reused_and_previous_phases_reduce_answer_budget(service, clock, monkeypatch):
    prepare_answer(service.state)
    budget = deadlines.ChatDeadline.start()
    seen, remaining = [], []
    original_provider = service.module.request_chat_json
    original_search = service.module.search_catalog

    def no_new_budget(cls):
        raise AssertionError("A supplied request budget must not be restarted")

    def provider_call(prompt, payload, **options):
        seen.append(options["deadline"])
        remaining.append(options["deadline"].remaining_seconds())
        result = original_provider(prompt, payload, **options)
        clock[0] += 7
        return result

    def search_call(request, *, deadline):
        seen.append(deadline)
        result = original_search(request, deadline=deadline)
        clock[0] += 3
        return result

    monkeypatch.setattr(deadlines.ChatDeadline, "start", classmethod(no_new_budget))
    monkeypatch.setattr(service.module, "request_chat_json", provider_call)
    monkeypatch.setattr(service.module, "search_catalog", search_call)
    response = service.module.answer_catalog_question(
        service.module.ChatRequest(message="Show GPUs."), deadline=budget,
    )
    assert response.answer == "Grounded synthetic answer."
    assert len(seen) == 3 and all(item is budget for item in seen)
    assert remaining == [30.0, 20.0]
    assert len(service.state.provider_calls) == 2 and len(service.state.search_calls) == 1


def test_initial_expiry_stops_before_provider_or_catalogue_lookup(service, clock):
    budget = deadlines.ChatDeadline.start()
    clock[0] = 30
    with pytest.raises(service.module.ChatServiceError) as caught:
        service.module.answer_catalog_question(
            service.module.ChatRequest(message="Show GPUs."), deadline=budget,
        )
    assert caught.value.status_code == 504
    assert caught.value.message == "The catalog assistant took too long to respond."
    assert service.state.provider_calls == [] and service.state.search_calls == []


@pytest.mark.parametrize("expire_after", ["planner", "search", "answer"])
def test_expired_phase_cannot_start_later_work_or_return_an_answer(service, clock, monkeypatch, caplog, expire_after):
    prepare_answer(service.state)
    budget = deadlines.ChatDeadline.start()
    original_provider = service.module.request_chat_json
    original_search = service.module.search_catalog

    def provider_call(prompt, payload, **options):
        result = original_provider(prompt, payload, **options)
        call_number = len(service.state.provider_calls)
        if (expire_after == "planner" and call_number == 1) or (expire_after == "answer" and call_number == 2):
            clock[0] = 31
        return result

    def search_call(request, *, deadline):
        result = original_search(request, deadline=deadline)
        if expire_after == "search":
            clock[0] = 31
        return result

    monkeypatch.setattr(service.module, "request_chat_json", provider_call)
    monkeypatch.setattr(service.module, "search_catalog", search_call)
    with pytest.raises(service.module.ChatServiceError) as caught:
        service.module.answer_catalog_question(
            service.module.ChatRequest(message=PRIVATE_MARKER), deadline=budget,
        )
    assert caught.value.status_code == 504
    assert caught.value.message == "The catalog assistant took too long to respond."
    assert PRIVATE_MARKER not in caplog.text
    assert len(service.state.provider_calls) == (2 if expire_after == "answer" else 1)
    assert len(service.state.search_calls) == (0 if expire_after == "planner" else 1)


@pytest.mark.parametrize("phase", ["provider", "search"])
def test_explicit_phase_deadline_error_keeps_fixed_504(service, clock, monkeypatch, caplog, phase):
    prepare_answer(service.state)

    def expired(*args, **kwargs):
        raise deadlines.ChatDeadlineExceeded(PRIVATE_MARKER)

    monkeypatch.setattr(service.module, "request_chat_json" if phase == "provider" else "search_catalog", expired)
    with pytest.raises(service.module.ChatServiceError) as caught:
        service.module.answer_catalog_question(service.module.ChatRequest(message="Show GPUs."))
    assert caught.value.status_code == 504
    assert caught.value.message == "The catalog assistant took too long to respond."
    assert PRIVATE_MARKER not in caplog.text


def test_unrelated_catalogue_failure_remains_safe_503(service, clock, monkeypatch, caplog):
    prepare_answer(service.state)

    def failed_search(*args, **kwargs):
        raise service.module.CatalogSearchError(PRIVATE_MARKER)

    monkeypatch.setattr(service.module, "search_catalog", failed_search)
    with pytest.raises(service.module.ChatServiceError) as caught:
        service.module.answer_catalog_question(service.module.ChatRequest(message="Show GPUs."))
    assert caught.value.status_code == 503
    assert caught.value.message == "Catalog search is temporarily unavailable."
    assert PRIVATE_MARKER not in caplog.text