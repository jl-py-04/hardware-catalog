"""Authentication quota boundaries, bounded state and concurrent work permits."""

from collections import Counter
from threading import Barrier, Event, Lock, Thread

import pytest

from auth_limits import AuthLimitError, AuthRequestLimiter


class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


def expect_limited(callback, seconds):
    with pytest.raises(AuthLimitError) as caught:
        callback()
    assert type(caught.value.retry_after) is int
    assert caught.value.retry_after == seconds
    assert str(caught.value) == "Too many authentication attempts. Please try again later."


@pytest.mark.parametrize(("operation", "limit"), [("login", 30), ("register", 10), ("delete", 10)])
def test_request_budget_and_exact_window_boundary(operation, limit):
    clock = Clock()
    limiter = AuthRequestLimiter(clock)
    for _ in range(limit):
        limiter.admit_request(operation)
    for _ in range(20):
        expect_limited(lambda: limiter.admit_request(operation), 60)
    assert len(limiter._attempts[operation]) == limit
    clock.now = 59.1
    expect_limited(lambda: limiter.admit_request(operation), 1)
    clock.now = 60
    limiter.admit_request(operation)
    assert len(limiter._attempts[operation]) == 1


@pytest.mark.parametrize("operation", ["unknown", None, []])
def test_invalid_operation_allocates_no_state(operation):
    limiter = AuthRequestLimiter(Clock())
    with pytest.raises(ValueError):
        limiter.admit_request(operation)
    assert all(not stamps for stamps in limiter._attempts.values())


def test_operation_budgets_are_independent_and_retry_rounds_up():
    clock = Clock()
    limiter = AuthRequestLimiter(clock)
    for _ in range(30):
        limiter.admit_request("login")
    limiter.admit_request("register")
    limiter.admit_request("delete")
    clock.now = 0.1
    expect_limited(lambda: limiter.admit_request("login"), 60)


def test_name_normalization_unknown_names_and_expiry():
    clock = Clock()
    limiter = AuthRequestLimiter(clock)
    for username in (" MiXeD_Name ", "mixed_name", "MIXED_NAME", "mixed_name", "mixed_name"):
        limiter.admit_login_name(username)
    expect_limited(lambda: limiter.admit_login_name("mixed_name"), 60)
    assert len(limiter._login_names) == 1
    assert all(isinstance(key, bytes) and len(key) == 32 for key in limiter._login_names)
    for _ in range(5):
        limiter.admit_login_name("unknown_name")
    expect_limited(lambda: limiter.admit_login_name("unknown_name"), 60)
    clock.now = 60
    limiter.admit_login_name("mixed_name")
    assert len(limiter._login_names) == 1


@pytest.mark.parametrize("username", [None, "   ", "x" * 31, "\ud800"])
def test_invalid_name_does_not_allocate_a_bucket(username):
    limiter = AuthRequestLimiter(Clock())
    with pytest.raises(ValueError):
        limiter.admit_login_name(username)
    assert limiter._login_names == {}


def test_name_capacity_fails_closed_until_a_whole_bucket_expires():
    clock = Clock()
    limiter = AuthRequestLimiter(clock)
    for stamp in (0, 10, 20, 30, 40):
        clock.now = stamp
        for index in range(512):
            limiter.admit_login_name("account_" + str(index))
    assert len(limiter._login_names) == 512
    assert sum(map(len, limiter._login_names.values())) == 2560
    clock.now = 50
    expect_limited(lambda: limiter.admit_login_name("new_account"), 50)
    clock.now = 60
    expect_limited(lambda: limiter.admit_login_name("new_account"), 40)
    assert len(limiter._login_names) == 512
    assert sum(map(len, limiter._login_names.values())) == 2048
    clock.now = 100
    limiter.admit_login_name("new_account")
    assert len(limiter._login_names) == 1


def test_work_permit_limit_release_and_underflow():
    limiter = AuthRequestLimiter(Clock())
    limiter.acquire_work()
    limiter.acquire_work()
    expect_limited(limiter.acquire_work, 1)
    assert limiter._active == 2
    limiter.release_work()
    limiter.acquire_work()
    limiter.release_work()
    limiter.release_work()
    assert limiter._active == 0
    with pytest.raises(RuntimeError, match="permit imbalance"):
        limiter.release_work()


def test_error_rejects_invalid_retry_metadata():
    for seconds in (0, -1, True, 1.1, "2"):
        with pytest.raises(ValueError):
            AuthLimitError(seconds)


def run_concurrent_admissions(callback, workers):
    barrier, lock, counts, errors = Barrier(workers + 1), Lock(), Counter(), []
    def worker():
        try:
            barrier.wait(timeout=5)
            try:
                callback()
                outcome = "allowed"
            except AuthLimitError:
                outcome = "denied"
            with lock:
                counts[outcome] += 1
        except Exception as error:
            with lock:
                errors.append(type(error).__name__)
    threads = [Thread(target=worker, daemon=True) for _ in range(workers)]
    for thread in threads:
        thread.start()
    barrier.wait(timeout=5)
    for thread in threads:
        thread.join(timeout=5)
    assert not any(thread.is_alive() for thread in threads)
    assert errors == []
    return counts


def test_concurrent_global_admission_is_atomic():
    limiter = AuthRequestLimiter(Clock())
    assert run_concurrent_admissions(lambda: limiter.admit_request("login"), 60) == {"allowed": 30, "denied": 30}


def test_concurrent_name_admission_is_atomic():
    limiter = AuthRequestLimiter(Clock())
    assert run_concurrent_admissions(lambda: limiter.admit_login_name("same_name"), 20) == {"allowed": 5, "denied": 15}


def test_two_concurrent_work_permits_remain_held_until_worker_finishes():
    limiter = AuthRequestLimiter(Clock())
    barrier, release, all_admitted = Barrier(21), Event(), Event()
    lock, counts, errors = Lock(), Counter(), []
    def worker():
        acquired = False
        try:
            barrier.wait(timeout=5)
            try:
                limiter.acquire_work()
                acquired, outcome = True, "allowed"
            except AuthLimitError:
                outcome = "denied"
            with lock:
                counts[outcome] += 1
                if sum(counts.values()) == 20:
                    all_admitted.set()
            if acquired and not release.wait(timeout=10):
                raise AssertionError("Synthetic work release timed out")
        except Exception as error:
            with lock:
                errors.append(type(error).__name__)
        finally:
            if acquired:
                limiter.release_work()
    threads = [Thread(target=worker, daemon=True) for _ in range(20)]
    for thread in threads:
        thread.start()
    try:
        barrier.wait(timeout=5)
        assert all_admitted.wait(timeout=5)
        assert counts == {"allowed": 2, "denied": 18}
        assert limiter._active == 2
    finally:
        release.set()
        for thread in threads:
            thread.join(timeout=5)
    assert not any(thread.is_alive() for thread in threads)
    assert errors == []
    assert limiter._active == 0