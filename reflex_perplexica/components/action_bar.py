"""Action bar component: wraps design-system ActionBar and binds it to ChatState."""

from __future__ import annotations

import reflex as rx

from reflex_perplexica import design_system as ds
from reflex_perplexica.states.chat import ChatState


def action_bar(
    message_id: rx.Var[str],
    query: rx.Var[str],
    content: rx.Var[str],
    sources: rx.Var[list[dict]],
    is_last: rx.Var[bool] | bool = False,
) -> rx.Component:
    """Renders the action bar for a message turn, wired to the ChatState handlers.

    The last assistant turn also gets Regenerate (disabled while streaming, D6).
    """
    # TTS state is scoped per message
    tts_state = rx.cond(
        ChatState.tts_message_id == message_id,
        ChatState.tts_state,
        "idle",
    )

    return rx.box(
        ds.action_bar(
            bookmarked=ChatState.bookmarked,
            tts_state=tts_state,
            layout="row",
            on_copy=lambda kind: ChatState.handle_copy(kind, query, content, sources),
            on_share=lambda: ChatState.handle_share(message_id),
            on_bookmark=ChatState.handle_bookmark,
            on_export_markdown=lambda: ChatState.handle_export_markdown(query, content, sources),
            on_export_pdf=lambda: ChatState.handle_export_pdf(query, content, sources),
            on_tts=lambda: ChatState.handle_tts(message_id, content),
        ),
        rx.cond(
            is_last,
            rx.el.button(
                rx.icon("refresh-cw", size=14),
                rx.text("Regenerate", class_name="text-xs font-medium"),
                on_click=ChatState.regenerate,
                disabled=ChatState.streaming,
                aria_label="Regenerate this answer",
                class_name="rxp-action inline-flex items-center gap-1.5 px-2 py-1 rounded-md "
                "cursor-pointer disabled:opacity-40 disabled:cursor-not-allowed "
                "transition-colors duration-150",
                color="var(--text-secondary)",
                _hover={"color": "var(--text-accent)"},
            ),
            rx.fragment(),
        ),
        class_name="mt-3 flex flex-wrap items-center gap-x-1 gap-y-2",
    )
