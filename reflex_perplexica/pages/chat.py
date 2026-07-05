"""Chat route page: active conversation thread + follow-up composer (task 6.1)."""

from __future__ import annotations

import reflex as rx

from reflex_perplexica.components.composer import composer
from reflex_perplexica.components.shell import app_shell
from reflex_perplexica.components.thread import error_card, message_thread
from reflex_perplexica.states.chat import ChatState
from reflex_perplexica.states.search import SearchState


def chat() -> rx.Component:
    """The active conversation view. Displays conversation thread and bottom composer."""
    return app_shell(
        rx.box(
            # Scrollable thread area
            rx.box(
                message_thread(),
                error_card(),
                class_name="flex-1 overflow-y-auto w-full space-y-6 pb-28",
            ),
            # Sticky bottom composer
            rx.box(
                composer(
                    placeholder="Ask a follow-up…",
                    on_submit=ChatState.submit_follow_up(SearchState.query),
                    show_uploader=True,
                    chat_id=ChatState.active_chat_id,
                ),
                class_name="fixed bottom-16 lg:bottom-4 left-0 lg:left-[240px] right-0 z-30 flex justify-center px-4 py-2 bg-gradient-to-t from-[var(--surface-primary)] via-[var(--surface-primary)] to-transparent",
            ),
            class_name="relative flex-1 flex flex-col min-h-0 w-full max-w-5xl mx-auto px-4 md:px-8 pt-6",
        )
    )
