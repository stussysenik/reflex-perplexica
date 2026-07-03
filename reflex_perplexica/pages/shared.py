"""Shared — read-only public view of a shared answer (`/s/{slug}`).

Standalone (no app shell), as in the reference. The Carbon theme zone is applied
locally so it renders correctly on its own. Content is resolved from the slug in the
data-layer slice; for now it renders the frame and a not-found fallback.
"""

from __future__ import annotations

import reflex as rx

from reflex_perplexica.states.shell import UIState


def shared() -> rx.Component:
    return rx.box(
        rx.box(
            rx.link(
                "FYOA",
                href="/",
                class_name="text-xl font-semibold tracking-tight no-underline",
                color="var(--text-primary)",
            ),
            rx.text("Shared answer", class_name="text-xs", color="var(--text-muted)"),
            class_name="flex items-center justify-between px-4 md:px-8 py-4",
            border_bottom="1px solid var(--border-default)",
        ),
        rx.box(
            rx.text(
                UIState.router.page.params.get("slug", ""),
                class_name="fyoa-mono text-xs mb-4",
                color="var(--text-muted)",
            ),
            rx.text(
                "This shared answer isn't available yet.",
                class_name="text-sm",
                color="var(--text-secondary)",
            ),
            class_name="w-full max-w-3xl mx-auto px-4 md:px-8 py-16",
        ),
        class_name=rx.color_mode_cond(
            light="fyoa-shell cds--g10 min-h-dvh",
            dark="fyoa-shell cds--g100 min-h-dvh",
        ),
    )
