"""Blocks component: renders the sequence of typed response blocks."""

from __future__ import annotations

import reflex as rx

from reflex_perplexica import design_system as ds
from reflex_perplexica.states.chat import ChatState


def render_block(
    block: rx.Var[dict],
    valid_indices: rx.Var[list[int]],
    streaming: rx.Var[bool] | bool = False,
) -> rx.Component:
    """Dynamic block renderer using runtime conditions for text, widgets, and suggestions."""
    return rx.cond(
        block["type"] == "text",
        rx.box(
            ds.cited_text(
                text=block["content"],
                valid_indices=valid_indices,
                size="md",
                streaming=streaming,
                on_cite=ChatState.handle_cite_click,
            ),
            class_name="fyoa-prose leading-relaxed text-[var(--text-primary)] my-2",
        ),
        rx.cond(
            block["type"] == "widget",
            rx.box(
                ds.widget_card(
                    kind=block["kind"],
                    title=block["title"],
                    data=block["data"],
                ),
                class_name="my-3 max-w-md",
            ),
            rx.cond(
                block["type"] == "suggestion",
                rx.box(
                    rx.text(
                        "Suggested follow-ups:",
                        class_name="text-xs font-semibold text-[var(--text-muted)] mb-2 mt-4",
                    ),
                    ds.suggestion_chips(
                        questions=block["questions"],
                        on_select=ChatState.submit_follow_up,
                    ),
                    class_name="fyoa-enter my-2",
                ),
                rx.fragment(),
            ),
        ),
    )


def blocks_list(
    blocks: rx.Var[list[dict]],
    valid_indices: rx.Var[list[int]],
    streaming: rx.Var[bool] | bool = False,
) -> rx.Component:
    """Renders the answer block sequence with inline citation and widget bindings.

    `valid_indices` is computed server-side (Message.source_indices /
    ChatState.active_source_indices) — list vars have no client-side `.map`.
    `streaming` drives CitedText's word-by-word reveal for the active turn only.
    """
    # Callers pass dict-shaped message fields typed Any; foreach needs a concrete
    # element type.
    blocks = rx.Var.create(blocks).to(list[dict])
    valid_indices = rx.Var.create(valid_indices).to(list[int])
    return rx.box(
        rx.foreach(
            blocks,
            lambda b: render_block(b, valid_indices, streaming),
        ),
        class_name="space-y-1 w-full",
    )
