"""Home — the search surface. Empty-state hero (centered composer) for now; the
active-conversation view (streaming answer + sources) lands in a later slice."""

from __future__ import annotations

import reflex as rx

from reflex_perplexica.components.composer import composer
from reflex_perplexica.components.shell import app_shell


def home() -> rx.Component:
    return app_shell(
        rx.box(
            rx.vstack(
                rx.heading(
                    "What do you want to know?",
                    size="7",
                    class_name="text-center font-semibold tracking-tight",
                    color="var(--text-primary)",
                ),
                rx.text(
                    "Ask anything. FYOA researches the open web and answers with sources.",
                    class_name="text-center text-sm",
                    color="var(--text-secondary)",
                ),
                composer(),
                spacing="5",
                align="center",
                class_name="w-full max-w-2xl",
            ),
            class_name="flex-1 flex items-center justify-center px-4 py-10",
        )
    )
