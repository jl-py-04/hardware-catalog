"""Validated messages and product references for the catalog assistant."""

from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator


MAX_CHAT_MESSAGE_LENGTH = 2000
MAX_CHAT_HISTORY_MESSAGES = 6
MAX_CHAT_HISTORY_LENGTH = 6000
MAX_CHAT_SOURCES = 5
MAX_INTEGER = 2_147_483_647

CatalogResource = Literal[
    "cpus",
    "gpus",
    "motherboards",
    "ram",
    "storage",
    "power-supplies",
    "cases",
    "cpu-coolers",
    "case-fans",
]


class _ChatModel(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        strict=True,
        str_strip_whitespace=True,
        hide_input_in_errors=True,
    )


class ChatMessage(_ChatModel):
    role: Literal["user", "assistant"]
    content: str = Field(
        min_length=1, max_length=MAX_CHAT_MESSAGE_LENGTH, repr=False,
    )


class ChatRequest(_ChatModel):
    message: str = Field(
        min_length=1, max_length=MAX_CHAT_MESSAGE_LENGTH, repr=False,
    )
    history: list[ChatMessage] = Field(
        default_factory=list, max_length=MAX_CHAT_HISTORY_MESSAGES,
    )

    @model_validator(mode="after")
    def validate_history(self) -> Self:
        if len(self.history) % 2:
            raise ValueError("History must contain complete user/assistant pairs.")
        for index, message in enumerate(self.history):
            expected_role = "user" if index % 2 == 0 else "assistant"
            if message.role != expected_role:
                raise ValueError("History must alternate user and assistant messages.")
        if sum(len(message.content) for message in self.history) > MAX_CHAT_HISTORY_LENGTH:
            raise ValueError("Chat history is too long.")
        return self


class ChatSource(_ChatModel):
    resource: CatalogResource
    id: int = Field(ge=1, le=MAX_INTEGER)
    manufacturer: str = Field(min_length=1, max_length=100)
    model: str = Field(min_length=1, max_length=100)


class ChatResponse(_ChatModel):
    answer: str = Field(min_length=1, max_length=MAX_CHAT_MESSAGE_LENGTH)
    sources: list[ChatSource] = Field(
        default_factory=list, max_length=MAX_CHAT_SOURCES,
    )

    @model_validator(mode="after")
    def validate_sources(self) -> Self:
        identities = [(source.resource, source.id) for source in self.sources]
        if len(identities) != len(set(identities)):
            raise ValueError("Product references must be unique.")
        return self


class CatalogSearchRequest(_ChatModel):
    resource: CatalogResource
    manufacturer: str | None = Field(default=None, min_length=1, max_length=100)
    model: str | None = Field(default=None, min_length=1, max_length=100)
    min_price: float | None = Field(
        default=None, ge=0, le=99_999_999.99, allow_inf_nan=False,
    )
    max_price: float | None = Field(
        default=None, ge=0, le=99_999_999.99, allow_inf_nan=False,
    )
    in_stock_only: bool = False
    item_ids: list[Annotated[int, Field(ge=1, le=MAX_INTEGER)]] = Field(
        default_factory=list, max_length=MAX_CHAT_SOURCES,
    )
    limit: int = Field(default=5, ge=1, le=MAX_CHAT_SOURCES)

    @model_validator(mode="after")
    def validate_filters(self) -> Self:
        if (
            self.min_price is not None
            and self.max_price is not None
            and self.min_price > self.max_price
        ):
            raise ValueError("Minimum price must not exceed maximum price.")
        if len(self.item_ids) != len(set(self.item_ids)):
            raise ValueError("Product IDs must be unique.")
        return self


class CatalogSearchResult(ChatSource):
    category: str = Field(min_length=1, max_length=50)
    price: float | None = Field(
        default=None, ge=0, le=99_999_999.99, allow_inf_nan=False,
    )
    stock: int | None = Field(default=None, ge=0, le=MAX_INTEGER)
    specifications: dict[str, str | int | bool | list[str] | None]


class CatalogSearchPlan(_ChatModel):
    searches: list[CatalogSearchRequest] = Field(max_length=3)


class ChatReference(_ChatModel):
    resource: CatalogResource
    id: int = Field(ge=1, le=MAX_INTEGER)


class ChatAnswerDraft(_ChatModel):
    answer: str = Field(min_length=1, max_length=MAX_CHAT_MESSAGE_LENGTH)
    references: list[ChatReference] = Field(min_length=1, max_length=MAX_CHAT_SOURCES)