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
) -> rx.Component:
    """Renders the action bar for a message turn, wired to the ChatState handlers."""
    # TTS state is scoped per message
    tts_state = rx.cond(
        ChatState.tts_message_id == message_id,
        ChatState.tts_state,
        "idle",
    )

    return ds.action_bar(
        bookmarked=ChatState.bookmarked,
        tts_state=tts_state,
        layout="row",
        on_copy=lambda kind: ChatState.handle_copy(kind, query, content, sources),
        on_share=lambda: ChatState.handle_share(message_id),
        on_bookmark=ChatState.handle_bookmark,
        on_export_markdown=lambda: ChatState.handle_export_markdown(query, content, sources),
        on_export_pdf=lambda: ChatState.handle_export_pdf(query, content, sources),
        on_tts=lambda: ChatState.handle_tts(message_id, content),
        class_name="mt-3",
    )
