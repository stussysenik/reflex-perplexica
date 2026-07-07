"""Sources panel component: displays reference sources for research answers."""

from __future__ import annotations

import reflex as rx

from reflex_perplexica import design_system as ds
from reflex_perplexica.states.chat import ChatState


def sources_panel(sources: rx.Var[list[dict]]) -> rx.Component:
    """Renders the sources list side panel for a message, highlighted on citation click."""
    # Callers pass dict-shaped message fields typed Any; foreach needs a concrete
    # element type.
    sources = rx.Var.create(sources).to(list[dict])

    def render_source(src: rx.Var[dict], idx: rx.Var[int]) -> rx.Component:
        card_state = rx.cond(
            src["index"] == ChatState.highlighted_source_index,
            "highlighted",
            "default",
        )
        # Staggered entrance, capped so later cards don't lag (D7).
        capped = rx.cond(idx < 6, idx, 5)
        return rx.box(
            ds.source_card(
                index=src["index"],
                title=src["title"],
                url=src["url"],
                snippet=src["snippet"],
                state=card_state,
            ),
            # Scroll anchor for handle_cite_click's rx.scroll_to(f"source-{index}").
            id="source-" + src["index"].to_string(),
            class_name="fyoa-enter fyoa-card-shadow rounded-lg",
            style={"--fyoa-enter-delay": (capped * 70).to_string() + "ms"},
        )

    return rx.cond(
        sources.length() > 0,
        rx.box(
            rx.heading("Sources", size="3", class_name="fyoa-balance font-semibold mb-3"),
            rx.box(
                rx.foreach(sources, render_source),
                class_name="flex flex-col gap-3 max-h-[500px] overflow-y-auto pr-1",
            ),
            class_name="w-full lg:w-[300px] shrink-0 p-4 border border-[var(--border-default)] rounded-xl bg-[var(--surface-whisper)]",
        ),
        rx.fragment(),
    )
