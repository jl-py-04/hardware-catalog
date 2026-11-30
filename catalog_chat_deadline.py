"""Share a monotonic time budget across one catalog chat request."""

from dataclasses import dataclass
from time import monotonic


CHAT_REQUEST_SECONDS = 30.0


class ChatDeadlineExceeded(TimeoutError):
    """Signal an expired request budget without exposing private details."""


@dataclass(frozen=True, slots=True)
class ChatDeadline:
    expires_at: float

    @classmethod
    def start(cls) -> "ChatDeadline":
        return cls(monotonic() + CHAT_REQUEST_SECONDS)

    def remaining_seconds(self) -> float:
        return max(0.0, self.expires_at - monotonic())

    def check(self) -> None:
        if self.remaining_seconds() <= 0:
            raise ChatDeadlineExceeded("The catalog assistant took too long to respond.")