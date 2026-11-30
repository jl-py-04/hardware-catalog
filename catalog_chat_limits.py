"""Apply bounded rolling chat quotas within one backend process."""

from collections import deque
from collections.abc import Callable
from math import ceil
from threading import Lock
from time import monotonic


class ChatRequestLimiter:
    def __init__(self, clock: Callable[[], float] | None = None):
        self._clock = monotonic if clock is None else clock
        self._attempts: deque[float] = deque()
        self._active = 0
        self._lock = Lock()

    def admit_request(self) -> int | None:
        with self._lock:
            now = self._clock()
            while self._attempts and self._attempts[0] <= now - 86_400:
                self._attempts.popleft()
            if len(self._attempts) >= 100:
                return max(1, ceil(self._attempts[0] + 86_400 - now))
            recent = [stamp for stamp in self._attempts if stamp > now - 60]
            if len(recent) >= 5:
                return max(1, ceil(recent[0] + 60 - now))
            self._attempts.append(now)
            return None

    def start_work(self) -> bool:
        with self._lock:
            if self._active >= 2:
                return False
            self._active += 1
            return True

    def finish_work(self) -> None:
        with self._lock:
            if self._active <= 0:
                raise RuntimeError("Chat work permit imbalance.")
            self._active -= 1