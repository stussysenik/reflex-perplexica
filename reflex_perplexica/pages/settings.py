"""Settings — Appearance, Search defaults, and per-mode budgets (task 8.2)."""

from __future__ import annotations

import reflex as rx

from reflex_perplexica import design_system as ds
from reflex_perplexica.components.shell import app_shell
from reflex_perplexica.states.search import MODES, SearchState
from reflex_perplexica.states.settings import SettingsState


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
            SettingsState.theme,
            SettingsState.change_theme,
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


def _mode_row(
    label: str,
    max_iter_var: rx.Var[int],
    set_iter_action,
    budget_var: rx.Var[int],
    set_budget_action,
    save_action,
    reset_action,
) -> rx.Component:
    return rx.box(
        rx.box(
            rx.text(label, class_name="text-sm font-semibold"),
            rx.text(
                f"Edit resource caps for {label} searches.",
                class_name="text-xs text-[var(--text-muted)]",
            ),
            class_name="mb-3",
        ),
        rx.flex(
            rx.hstack(
                rx.box(
                    rx.text(
                        "Max Iterations",
                        class_name="text-[10px] font-medium text-[var(--text-muted)] mb-1",
                    ),
                    rx.input(
                        value=max_iter_var.to(str),
                        on_change=set_iter_action,
                        type="number",
                        size="1",
                        class_name="w-24 border border-[var(--border-default)] rounded-md px-2",
                    ),
                ),
                rx.box(
                    rx.text(
                        "Time Budget (ms)",
                        class_name="text-[10px] font-medium text-[var(--text-muted)] mb-1",
                    ),
                    rx.input(
                        value=budget_var.to(str),
                        on_change=set_budget_action,
                        type="number",
                        size="1",
                        class_name="w-32 border border-[var(--border-default)] rounded-md px-2",
                    ),
                ),
                spacing="3",
            ),
            rx.hstack(
                rx.button(
                    "Save",
                    on_click=save_action,
                    size="1",
                    variant="classic",
                    class_name="cursor-pointer",
                ),
                rx.button(
                    "Reset",
                    on_click=reset_action,
                    size="1",
                    variant="outline",
                    class_name="cursor-pointer",
                ),
                spacing="2",
                align="end",
            ),
            class_name="flex flex-col sm:flex-row sm:items-end justify-between gap-4 bg-[var(--surface-whisper)] p-3 rounded-lg border border-[var(--border-default)]",
        ),
        class_name="py-4 border-b border-[var(--border-default)] last:border-b-0",
    )


def _mode_budgets() -> rx.Component:
    return _section(
        "Search budgets",
        "Configure maximum iterations and soft milliseconds limit for each search tier.",
        rx.box(
            _mode_row(
                "Speed Mode",
                SettingsState.speed_max_iterations,
                SettingsState.set_speed_iter,
                SettingsState.speed_time_budget_ms,
                SettingsState.set_speed_budget,
                SettingsState.save_mode("speed"),
                SettingsState.reset_mode("speed"),
            ),
            _mode_row(
                "Balanced Mode",
                SettingsState.balanced_max_iterations,
                SettingsState.set_balanced_iter,
                SettingsState.balanced_time_budget_ms,
                SettingsState.set_balanced_budget,
                SettingsState.save_mode("balanced"),
                SettingsState.reset_mode("balanced"),
            ),
            _mode_row(
                "Quality Mode",
                SettingsState.quality_max_iterations,
                SettingsState.set_quality_iter,
                SettingsState.quality_time_budget_ms,
                SettingsState.set_quality_budget,
                SettingsState.save_mode("quality"),
                SettingsState.reset_mode("quality"),
            ),
        ),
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
