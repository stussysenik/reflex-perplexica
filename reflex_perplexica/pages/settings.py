"""Settings — Appearance, Search defaults, and per-mode budgets.

Matches the reference's user-configurable surface (theme + default mode + per-mode
iteration/time budget); no model/provider picker (that stays server-side). Per-mode
budgets are shown read-only here and become backend-persisted in the data slice.
"""

from __future__ import annotations

import reflex as rx
from reflex.style import set_color_mode

from reflex_perplexica import design_system as ds
from reflex_perplexica.components.shell import app_shell
from reflex_perplexica.states.search import MODES, SearchState

_ITERATIONS = {"speed": 2, "balanced": 8, "quality": 25}


def _section(title: str, description: str, *body: rx.Component) -> rx.Component:
    return ds.tile(
        rx.heading(title, size="4", class_name="font-semibold"),
        rx.text(description, class_name="text-sm mt-1 mb-4", color="var(--text-secondary)"),
        *body,
        density="comfortable",
    )


def _segmented(options: list[tuple[str, str]], active_id, on_select) -> rx.Component:
    def btn(opt_id: str, label: str) -> rx.Component:
        active = active_id == opt_id
        return rx.box(
            rx.text(label, class_name="text-sm font-medium"),
            on_click=on_select(opt_id),
            role="radio",
            aria_checked=rx.cond(active, "true", "false"),
            class_name="px-4 py-2 rounded-lg cursor-pointer transition-colors duration-150 select-none",
            background=rx.cond(active, "var(--surface-primary)", "transparent"),
            color=rx.cond(active, "var(--text-accent)", "var(--text-muted)"),
            box_shadow=rx.cond(active, "0 1px 2px rgba(0,0,0,0.08)", "none"),
        )

    return rx.box(
        *[btn(oid, label) for oid, label in options],
        role="radiogroup",
        class_name="inline-flex items-center gap-1 p-1 rounded-xl",
        background="var(--surface-hover)",
    )


def _appearance() -> rx.Component:
    return _section(
        "Appearance",
        "Choose how FYOA looks.",
        _segmented(
            [("system", "System"), ("light", "Light"), ("dark", "Dark")],
            rx.color_mode,
            set_color_mode,
        ),
    )


def _search_defaults() -> rx.Component:
    return _section(
        "Search defaults",
        "The optimization mode new searches start with.",
        _segmented(
            [(m["id"], m["label"]) for m in MODES],
            SearchState.mode,
            SearchState.set_mode,
        ),
    )


def _mode_budgets() -> rx.Component:
    def row(m: dict[str, str]) -> rx.Component:
        return rx.box(
            rx.box(
                rx.text(m["label"], class_name="text-sm font-medium"),
                rx.text(m["hint"], class_name="text-xs", color="var(--text-muted)"),
            ),
            rx.box(
                ds.tag(f"{_ITERATIONS[m['id']]} iterations", variant="info", size="sm"),
                ds.tag(m["eta"], variant="neutral", size="sm"),
                class_name="flex items-center gap-2",
            ),
            class_name="flex items-center justify-between py-3",
            border_bottom="1px solid var(--border-default)",
        )

    return _section(
        "Search modes",
        "Iteration cap and soft time budget for each optimization mode.",
        rx.box(*[row(m) for m in MODES]),
    )


def settings() -> rx.Component:
    return app_shell(
        rx.box(
            rx.heading("Settings", size="7", class_name="font-semibold tracking-tight mb-6"),
            rx.vstack(
                _appearance(),
                _search_defaults(),
                _mode_budgets(),
                spacing="4",
                class_name="w-full",
            ),
            class_name="w-full max-w-3xl mx-auto px-4 md:px-8 py-8",
        )
    )
