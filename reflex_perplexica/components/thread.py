"""Thread component: renders user and assistant turns in the conversation."""

from __future__ import annotations

import reflex as rx

from reflex_perplexica.components.action_bar import action_bar
from reflex_perplexica.components.blocks import blocks_list
from reflex_perplexica.components.progress import progress_timeline
from reflex_perplexica.components.sources import sources_panel
from reflex_perplexica.states.chat import ChatState


def _user_message(msg: rx.Var[dict]) -> rx.Component:
    return rx.box(
        rx.box(
            rx.text(msg["query"], class_name="text-sm font-medium"),
            class_name="self-end bg-[var(--surface-hover)] border border-[var(--border-default)] px-4 py-2.5 rounded-2xl max-w-[80%]",
            color="var(--text-primary)",
        ),
        class_name="flex flex-col items-end my-4 w-full",
    )


def _assistant_message(msg: rx.Var[dict], is_last: rx.Var[bool]) -> rx.Component:
    # Completed/persisted turns only. The in-flight turn renders on the dedicated
    # active_turn() surface below — during a turn the last message is the user's,
    # so no assistant message exists here to gate a streaming branch on.
    # Turn text for copy/TTS is Message.text_content, computed server-side.
    return rx.box(
        rx.box(
            # Answer content container — enters with the shared recipe (D7).
            rx.box(
                blocks_list(msg["blocks"], msg["source_indices"]),
                action_bar(
                    msg["id"],
                    msg["query"],
                    msg["text_content"],
                    msg["sources"],
                    is_last=is_last,
                ),
                class_name="fyoa-enter flex-1 min-w-0",
            ),
            # Sources Panel rendered side-by-side
            sources_panel(msg["sources"]),
            class_name="flex flex-col lg:flex-row gap-6 w-full",
        ),
        class_name="flex flex-col my-6 border-b border-[var(--border-default)] pb-6 w-full",
    )


def active_turn() -> rx.Component:
    """Streaming render host for the in-flight turn, gated on ``ChatState.streaming``
    rather than a persisted assistant message.

    This is the missing surface: during a turn the last row in ``messages`` is the
    user's query, so ``_assistant_message`` never mounts. This component gives every
    already-built streaming behavior — progress timeline, word-by-word reveal, live
    sources, and the action bar — a place to appear from the ``active_*`` vars. On
    completion ``streaming`` flips false, this unmounts, and the persisted assistant
    turn renders the completed path: a clean handoff with no double-render.
    """
    return rx.cond(
        ChatState.streaming,
        rx.box(
            rx.box(
                rx.box(
                    progress_timeline(),
                    blocks_list(
                        ChatState.active_blocks,
                        ChatState.active_source_indices,
                        streaming=True,
                    ),
                    action_bar(
                        ChatState.active_message_id,
                        ChatState.active_query,
                        ChatState.active_text,
                        ChatState.active_sources,
                        is_last=True,
                    ),
                    class_name="fyoa-enter flex-1 min-w-0",
                ),
                sources_panel(ChatState.active_sources),
                class_name="flex flex-col lg:flex-row gap-6 w-full",
            ),
            class_name="flex flex-col my-6 border-b border-[var(--border-default)] pb-6 w-full",
        ),
        rx.fragment(),
    )


def render_message(msg: rx.Var[dict], is_last: rx.Var[bool]) -> rx.Component:
    """Renders a single conversation turn, dynamically dispatching by role."""
    return rx.cond(
        msg["role"] == "user",
        _user_message(msg),
        _assistant_message(msg, is_last),
    )


def message_thread() -> rx.Component:
    """Renders the entire conversation thread history."""
    return rx.box(
        rx.foreach(
            ChatState.messages,
            lambda msg, idx: render_message(
                msg,
                idx == ChatState.messages.length() - 1,
            ),
        ),
        class_name="w-full space-y-4",
    )


def error_card() -> rx.Component:
    """Renders a stage-attributed failure card with a retry button."""
    return rx.cond(
        ChatState.active_error != "",
        rx.box(
            rx.box(
                rx.icon("alert-triangle", size=20, color="var(--text-danger)"),
                rx.heading(
                    "Research Failed",
                    size="3",
                    class_name="font-semibold text-[var(--text-danger)]",
                ),
                class_name="flex items-center gap-2 mb-2",
            ),
            rx.text(ChatState.active_error, class_name="text-sm text-[var(--text-secondary)] mb-4"),
            rx.button(
                "Retry research",
                on_click=ChatState.poll_workflow,
                variant="outline",
                color_scheme="red",
            ),
            class_name="w-full p-4 rounded-xl border border-[var(--text-danger)] bg-[var(--surface-hover)] my-4",
        ),
        rx.fragment(),
    )
