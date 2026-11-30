"""Display the catalog assistant conversation and connect its state events."""

import reflex as rx

from .catalog_chat_client import ChatSourceData
from .catalog_chat_state import CatalogChatState, ChatTurn


def _chat_source(source: rx.Var[ChatSourceData]) -> rx.Component:
    return rx.vstack(
        rx.text(
            source.manufacturer, " ", source.model,
            size="1", weight="medium", overflow_wrap="anywhere", width="100%",
        ),
        rx.hstack(
            rx.text(source.resource, " · ID ", source.id, size="1", color="gray"),
            rx.link(
                "Browse category",
                href="/" + source.resource,
                aria_label="Browse " + source.resource + " category",
                size="1",
            ),
            spacing="2",
            wrap="wrap",
            align="center",
        ),
        spacing="1",
        align="start",
        width="100%",
    )


def _chat_turn(turn: rx.Var[ChatTurn]) -> rx.Component:
    return rx.vstack(
        rx.text("You", size="1", weight="bold", color="gray"),
        rx.text(turn.question, size="2", white_space="pre-wrap", overflow_wrap="anywhere"),
        rx.text("Catalog assistant", size="1", weight="bold", color="gray"),
        rx.text(turn.answer, size="2", white_space="pre-wrap", overflow_wrap="anywhere"),
        rx.cond(
            turn.sources.length() > 0,
            rx.vstack(
                rx.text("Catalog references", size="1", weight="bold"),
                rx.foreach(turn.sources, _chat_source),
                spacing="2",
                align="start",
                width="100%",
            ),
        ),
        spacing="2",
        align="start",
        width="100%",
        padding="0.75rem",
        border="1px solid #243f60",
        border_radius="0.75rem",
        background=rx.color("gray", 2),
    )


def catalog_chat() -> rx.Component:
    return rx.box(
        rx.popover.root(
            rx.popover.trigger(
                rx.icon_button(
                    rx.icon("message-circle", size=20),
                    size="3",
                    variant="soft",
                    border="1px solid #243f60",
                    _hover={"border_color": "#355578"},
                    type="button",
                    aria_label="Open catalog chat",
                    title="Open catalog chat",
                ),
            ),
            rx.popover.content(
                rx.vstack(
                    rx.hstack(
                        rx.heading(
                            "Catalog assistant",
                            id="catalog-chat-title",
                            size="4",
                            as_="h2",
                        ),
                        rx.spacer(),
                        rx.popover.close(
                            rx.icon_button(
                                rx.icon("x", size=16),
                                size="2",
                                variant="ghost",
                                type="button",
                                aria_label="Close catalog chat",
                                title="Close catalog chat",
                            ),
                        ),
                        align="center",
                        width="100%",
                    ),
                    rx.text("Ask about hardware in this catalog.", size="2", color="gray"),
                    rx.cond(
                        (CatalogChatState.turns.length() > 0) | CatalogChatState.is_sending,
                        rx.auto_scroll(
                            rx.foreach(CatalogChatState.turns, _chat_turn),
                            rx.cond(
                                CatalogChatState.is_sending,
                                rx.vstack(
                                    rx.text("You", size="1", weight="bold", color="gray"),
                                    rx.text(
                                        CatalogChatState.pending_message,
                                        size="2",
                                        white_space="pre-wrap",
                                        overflow_wrap="anywhere",
                                    ),
                                    spacing="2",
                                    align="start",
                                    width="100%",
                                ),
                            ),
                            display="flex",
                            flex_direction="column",
                            gap="0.75rem",
                            max_height="18rem",
                            width="100%",
                            role="log",
                            aria_label="Recent conversation",
                            aria_live="polite",
                        ),
                    ),
                    rx.text(
                        rx.cond(
                            CatalogChatState.is_sending,
                            "Searching the catalog...",
                            "Only recent messages are kept.",
                        ),
                        id="catalog-chat-status",
                        role="status",
                        aria_live="polite",
                        size="1",
                        color="gray",
                    ),                                       
                    rx.text(
                        "AI answers may be inaccurate. Your messages and relevant catalog data are sent to Groq.",
                        size="1",
                        color="gray",
                    ),
                    rx.cond(
                        CatalogChatState.error_message != "",
                        rx.callout(
                            CatalogChatState.error_message,
                            icon="info",
                            color_scheme="red",
                            size="1",
                            role="alert",
                            width="100%",
                        ),
                    ),
                    rx.el.label(
                        "Your message",
                        html_for="catalog-chat-message",
                        font_size="0.875rem",
                        font_weight="500",
                    ),
                    rx.text_area(
                        id="catalog-chat-message",
                        value=CatalogChatState.message,
                        on_change=CatalogChatState.set_message,
                        placeholder="Ask a hardware question...",
                        aria_describedby="catalog-chat-status",
                        disabled=CatalogChatState.is_sending,
                        max_length=2000,
                        debounce_timeout=0,
                        min_height="6rem",
                        width="100%",
                    ),
                    rx.text(CatalogChatState.message.length(), " / 2000", size="1", color="gray"),
                    rx.hstack(
                        rx.button(
                            "Send",
                            on_click=CatalogChatState.send_message,
                            type="button",
                            disabled=~CatalogChatState.can_send,
                            loading=CatalogChatState.is_sending,
                            aria_label="Send message",
                            background="#17314f",
                            color="white",
                            _hover={"background": "#1d3d61"},
                            flex="1",
                        ),
                        rx.button(
                            "Clear",
                            on_click=CatalogChatState.clear_chat,
                            type="button",
                            variant="soft",
                            disabled=CatalogChatState.is_sending,
                            aria_label="Clear chat",
                            border="1px solid #243f60",
                        ),
                        spacing="2",
                        width="100%",
                    ),
                    spacing="3",
                    align="start",
                    width="100%",
                ),
                side="bottom",
                align="end",
                side_offset=8,
                collision_padding=16,
                width="min(24rem, calc(100vw - 2rem))",
                max_height="var(--radix-popover-content-available-height)",
                overflow_y="auto",
                border="1px solid #243f60",
                border_radius="1rem",
                aria_labelledby="catalog-chat-title",
                aria_describedby="catalog-chat-status",
                z_index="30",
            ),
            modal=False,
        ),
        position="fixed",
        top="5rem",
        right="2rem",
        z_index="20",
    )