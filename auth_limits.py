"""Bound authentication attempts and password work within one backend process.

Budgets are shared by all callers. A restart resets them; deployments must use
one backend worker/replica until a shared limiter is introduced. No passwords,
tokens, IP addresses or raw request bodies are retained.
"""

from collections import deque
from hashlib import sha256
from math import ceil
from threading import Lock
from time import monotonic
from typing import Callable


WINDOW_SECONDS = 60
REQUEST_LIMITS = {"login": 30, "register": 10, "delete": 10}
LOGIN_NAME_LIMIT = 5
MAX_LOGIN_NAMES = 512
MAX_ACTIVE_PASSWORD_OPERATIONS = 2


class AuthLimitError(Exception):
    """A temporary refusal with safe Retry-After metadata."""

    def __init__(self, retry_after: int):
        if type(retry_after) is not int or retry_after < 1:
            raise ValueError("Invalid authentication retry interval.")
        self.retry_after = retry_after
        super().__init__("Too many authentication attempts. Please try again later.")


class AuthRequestLimiter:
    """Thread-safe, bounded rolling windows and actual password-work permits."""

    def __init__(self, clock: Callable[[], float] = monotonic):
        self._clock = clock
        self._attempts: dict[str, deque[float]] = {
            operation: deque() for operation in REQUEST_LIMITS
        }
        self._login_names: dict[bytes, deque[float]] = {}
        self._active = 0
        self._lock = Lock()

    def admit_request(self, operation: str) -> None:
        """Call before parsing; malformed attempts also consume the shared budget."""
        if not isinstance(operation, str) or operation not in REQUEST_LIMITS:
            raise ValueError("Unknown authentication operation.")
        with self._lock:
            now = self._clock()
            stamps = self._attempts[operation]
            while stamps and stamps[0] <= now - WINDOW_SECONDS:
                stamps.popleft()
            if len(stamps) >= REQUEST_LIMITS[operation]:
                raise AuthLimitError(max(1, ceil(stamps[0] + WINDOW_SECONDS - now)))
            stamps.append(now)

    def admit_login_name(self, username: str) -> None:
        """Treat known and unknown normalized names equally before authentication.

        Call after the endpoint's existing username length/nonblank checks.
        Hashing the name avoids retaining the original submitted identifier.
        """
        if not isinstance(username, str):
            raise ValueError("Invalid authentication login name.")
        normalized = username.strip().lower()
        if not normalized or len(normalized) > 30:
            raise ValueError("Invalid authentication login name.")
        try:
            key = sha256(normalized.encode("utf-8")).digest()
        except UnicodeEncodeError:
            raise ValueError("Invalid authentication login name.") from None

        with self._lock:
            now = self._clock()
            for old_key, stamps in list(self._login_names.items()):
                while stamps and stamps[0] <= now - WINDOW_SECONDS:
                    stamps.popleft()
                if not stamps:
                    del self._login_names[old_key]
            stamps = self._login_names.get(key)
            if stamps is None:
                if len(self._login_names) >= MAX_LOGIN_NAMES:
                    # A slot becomes free only when an entire name bucket expires.
                    first_free = min(values[-1] + WINDOW_SECONDS
                                     for values in self._login_names.values())
                    raise AuthLimitError(max(1, ceil(first_free - now)))
                stamps = self._login_names[key] = deque()
            if len(stamps) >= LOGIN_NAME_LIMIT:
                raise AuthLimitError(max(1, ceil(stamps[0] + WINDOW_SECONDS - now)))
            stamps.append(now)

    def acquire_work(self) -> None:
        """Call inside the sync endpoint immediately before password work."""
        with self._lock:
            if self._active >= MAX_ACTIVE_PASSWORD_OPERATIONS:
                raise AuthLimitError(1)
            self._active += 1

    def release_work(self) -> None:
        """Call from that same sync worker's finally block."""
        with self._lock:
            if self._active <= 0:
                raise RuntimeError("Authentication work permit imbalance.")
            self._active -= 1