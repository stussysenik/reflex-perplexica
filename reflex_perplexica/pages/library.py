"""Library — chat history across Chats / Bookmarks / Archive / Trash.

The tab shell and empty states are real; persistence (the Postgres-backed chat
lifecycle: active/bookmarked/archived/trashed with 30-day purge) is wired in the
data-layer slice. State lives here until it grows enough to warrant its own module.
"""

from __future__ import annotations

import reflex as rx

from reflex_perplexica.components.shell import app_shell

_TABS: list[tuple[str, str, str]] = [
    ("chats", "Chats", "Your conversations will appear here."),
    ("bookmarks", "Bookmarks", "Answers you bookmark will be saved here."),
    ("archive", "Archive", "Archived conversations live here."),
    ("trash", "Trash", "Deleted conversations are purged after 30 days."),
]


class LibraryState(rx.State):
    tab: str = "chats"

    @rx.event
    def set_tab(self, tab: str) -> None:
        self.tab = tab


def _tab_button(tab_id: str, label: str) -> rx.Component:
    active = LibraryState.tab == tab_id
    return rx.box(
        rx.text(label, class_name="text-sm font-medium"),
        on_click=LibraryState.set_tab(tab_id),
        role="tab",
        aria_selected=rx.cond(active, "true", "false"),
        class_name="px-4 py-2.5 cursor-pointer transition-colors duration-150 -mb-px",
        color=rx.cond(active, "var(--text-accent)", "var(--text-muted)"),
        border_bottom=rx.cond(active, "2px solid var(--accent)", "2px solid transparent"),
        _hover={"color": "var(--text-accent)"},
    )


def _empty(icon: str, message: str) -> rx.Component:
    return rx.box(
        rx.icon(icon, size=32, color="var(--text-muted)"),
        rx.text(message, class_name="text-sm mt-3", color="var(--text-secondary)"),
        class_name="flex flex-col items-center justify-center py-24 text-center",
    )


def library() -> rx.Component:
    return app_shell(
        rx.box(
            rx.heading("Library", size="7", class_name="font-semibold tracking-tight mb-4"),
            rx.box(
                *[_tab_button(t, label) for t, label, _ in _TABS],
                role="tablist",
                class_name="flex items-center gap-1",
                border_bottom="1px solid var(--border-default)",
            ),
            rx.match(
                LibraryState.tab,
                *[(t, _empty("inbox", msg)) for t, _, msg in _TABS],
                _empty("inbox", "Nothing here yet."),
            ),
            class_name="w-full max-w-4xl mx-auto px-4 md:px-8 py-8",
        )
    )
