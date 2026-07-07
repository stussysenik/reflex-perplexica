"""Chat route page: active conversation thread + follow-up composer (task 6.1)."""

from __future__ import annotations

import reflex as rx

from reflex_perplexica import design_system as ds
from reflex_perplexica.components.composer import composer
from reflex_perplexica.components.shell import app_shell
from reflex_perplexica.components.thread import active_turn, error_card, message_thread
from reflex_perplexica.states.chat import ChatState
from reflex_perplexica.states.search import SearchState


def chat() -> rx.Component:
    """The active conversation view. Displays conversation thread and bottom composer."""
    return app_shell(
        rx.box(
            # The thread column owns the scroll (D4): follows the stream while the
            # reader is at the bottom, unlocks on scroll-up, offers a scroll-to-bottom.
            ds.stick_to_bottom(
                rx.box(
                    message_thread(),
                    # Active-turn streaming surface — the in-flight answer, progress,
                    # and sources, decoupled from the persisted message list.
                    active_turn(),
                    error_card(),
                    class_name="w-full space-y-6 pb-28",
                ),
                streaming=ChatState.streaming,
            ),
            # Sticky bottom composer — Send morphs to Stop while streaming.
            rx.box(
                composer(
                    placeholder="Ask a follow-up…",
                    on_submit=ChatState.submit_follow_up(SearchState.query),
                    show_uploader=True,
                    chat_id=ChatState.active_chat_id,
                    streaming=ChatState.streaming,
                    on_stop=ChatState.stop_generation,
                ),
                class_name="fixed bottom-16 lg:bottom-4 left-0 lg:left-[240px] right-0 z-30 flex justify-center px-4 py-2 bg-gradient-to-t from-[var(--surface-primary)] via-[var(--surface-primary)] to-transparent",
            ),
            class_name="relative flex-1 flex flex-col min-h-0 overflow-hidden w-full max-w-5xl mx-auto px-4 md:px-8 pt-6",
        )
    )
