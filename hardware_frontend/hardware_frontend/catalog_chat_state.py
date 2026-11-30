"""Manage the catalog chat input, bounded conversation and request status."""

import asyncio

import reflex as rx
from pydantic import BaseModel, Field

from .catalog_chat_client import (
    ChatAPIError,
    ChatResponseData,
    ChatSourceData,
    send_chat_message,
)


_MAX_MESSAGE_LENGTH = 2000
_MAX_TURNS = 3
_MAX_HISTORY_CHARACTERS = 6000


class ChatTurn(BaseModel):
    question: str
    answer: str
    sources: list[ChatSourceData] = Field(default_factory=list)


def _trim_turns(turns: list[ChatTurn]) -> list[ChatTurn]:
    kept = list(turns[-_MAX_TURNS:])
    while kept and sum(len(turn.question) + len(turn.answer) for turn in kept) > _MAX_HISTORY_CHARACTERS:
        kept.pop(0)
    return kept


class CatalogChatState(rx.State):
    message: str = ""
    turns: list[ChatTurn] = []
    pending_message: str = ""
    is_sending: bool = False
    error_message: str = ""

    @rx.var
    def can_send(self) -> bool:
        return not self.is_sending and 0 < len(self.message.strip()) <= _MAX_MESSAGE_LENGTH

    @rx.event
    def set_message(self, value: str) -> None:
        if self.is_sending:
            return
        self.message = value[:_MAX_MESSAGE_LENGTH]
        self.error_message = ""

    @rx.event
    def clear_chat(self) -> None:
        if self.is_sending:
            return
        self.message = ""
        self.turns = []
        self.pending_message = ""
        self.error_message = ""

    @rx.event(background=True)
    async def send_message(self):
        owns_request = False
        try:
            async with self:
                if self.is_sending:
                    return
                question = self.message.strip()
                if not question:
                    self.error_message = "Please enter a hardware question."
                    return
                if len(question) > _MAX_MESSAGE_LENGTH:
                    self.error_message = "Messages can contain at most 2000 characters."
                    return
                history = []
                for turn in _trim_turns(self.turns):
                    history.extend([
                        {"role": "user", "content": turn.question},
                        {"role": "assistant", "content": turn.answer},
                    ])
                owns_request = True
                self.is_sending = True
                self.pending_message = question
                self.error_message = ""

            response = await asyncio.to_thread(send_chat_message, question, history)
            response = ChatResponseData.model_validate(response.model_dump(warnings=False))
            async with self:
                turn = ChatTurn(question=question, answer=response.answer, sources=response.sources)
                self.turns = _trim_turns([*self.turns, turn])
                self.message = ""
        except ChatAPIError as error:
            async with self:
                self.error_message = error.message
                if error.retry_after is not None:
                    self.error_message += f" Retry after {error.retry_after} seconds."
        except Exception:
            async with self:
                self.error_message = "The chat request failed. Please try again."
        finally:
            if owns_request:
                async with self:
                    self.is_sending = False
                    self.pending_message = ""