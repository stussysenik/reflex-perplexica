"""Library — chat history across Chats / Bookmarks / Archive / Trash (task 8.1)."""

from __future__ import annotations

import reflex as rx

from reflex_perplexica import design_system as ds
from reflex_perplexica.components.shell import app_shell
from reflex_perplexica.states.library import LibraryState

_TABS: list[tuple[str, str, str]] = [
    ("chats", "Chats", "Your conversations will appear here."),
    ("bookmarks", "Bookmarks", "Answers you bookmark will be saved here."),
    ("archive", "Archive", "Archived conversations live here."),
    ("trash", "Trash", "Deleted conversations are purged after 30 days."),
]


def _tab_button(tab_id: str, label: str) -> rx.Component:
    active = LibraryState.active_tab == tab_id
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


def _chat_row(chat: rx.Var[dict]) -> rx.Component:
    is_trash = LibraryState.active_tab == "trash"
    is_bookmarked = chat["bookmarked_at"] != None  # noqa: E711
    is_archived = chat["archived_at"] != None  # noqa: E711
    days_left = LibraryState.trash_days[chat["id"]]

    return ds.tile(
        rx.flex(
            # Left: info & click to open
            rx.box(
                rx.text(
                    chat["title"],
                    class_name="text-sm font-semibold hover:underline cursor-pointer",
                    on_click=LibraryState.reopen_chat(chat["id"]),
                    color="var(--text-primary)",
                ),
                rx.hstack(
                    ds.tag(chat["mode"], variant="info", size="sm"),
                    rx.text(
                        "Created: " + chat["created_at"].to(str)[:19],
                        class_name="text-[10px] text-[var(--text-secondary)]",
                    ),
                    spacing="2",
                    align="center",
                    class_name="mt-2",
                ),
                class_name="flex-1",
            ),
            # Right: actions & lifecycles
            rx.cond(
                is_trash,
                rx.hstack(
                    rx.box(
                        rx.text(
                            f"{days_left}d left",
                            class_name="text-xs font-semibold text-[var(--text-danger)]",
                        ),
                        class_name="px-2 py-0.5 rounded border border-[var(--text-danger)] bg-red-50/10",
                    ),
                    rx.button(
                        "Restore",
                        on_click=LibraryState.restore_chat(chat["id"]),
                        size="1",
                        variant="classic",
                    ),
                    rx.button(
                        "Purge",
                        on_click=LibraryState.confirm_purge(chat["id"]),
                        size="1",
                        variant="classic",
                        color_scheme="red",
                    ),
                    spacing="2",
                    align="center",
                ),
                rx.hstack(
                    # Bookmark action
                    rx.box(
                        rx.icon(
                            rx.cond(is_bookmarked, "bookmark-check", "bookmark"),
                            size=18,
                        ),
                        on_click=LibraryState.toggle_bookmark(chat["id"], is_bookmarked),
                        class_name="cursor-pointer p-1.5 rounded-lg hover:bg-[var(--surface-hover)]",
                        color=rx.cond(is_bookmarked, "var(--text-accent)", "var(--text-muted)"),
                    ),
                    # Archive action
                    rx.box(
                        rx.icon(
                            rx.cond(is_archived, "archive-restore", "archive"),
                            size=18,
                        ),
                        on_click=LibraryState.toggle_archive(chat["id"], is_archived),
                        class_name="cursor-pointer p-1.5 rounded-lg hover:bg-[var(--surface-hover)]",
                        color=rx.cond(is_archived, "var(--text-accent)", "var(--text-muted)"),
                    ),
                    # Move to trash action
                    rx.box(
                        rx.icon("trash-2", size=18),
                        on_click=LibraryState.move_to_trash(chat["id"]),
                        class_name="cursor-pointer p-1.5 rounded-lg hover:bg-[var(--surface-hover)] text-red-500",
                    ),
                    spacing="2",
                    align="center",
                ),
            ),
            align="center",
            justify="between",
        ),
        density="compact",
        class_name="border border-[var(--border-default)] rounded-xl w-full",
    )


def _purge_dialog() -> rx.Component:
    return rx.cond(
        LibraryState.purge_confirm_id != "",
        rx.box(
            rx.box(
                rx.heading(
                    "Delete permanently?",
                    size="4",
                    class_name="font-semibold text-[var(--text-danger)] mb-2",
                ),
                rx.text(
                    "This will permanently delete this conversation and all associated references. This action is irreversible.",
                    class_name="text-sm text-[var(--text-secondary)] mb-4",
                ),
                rx.hstack(
                    rx.button(
                        "Delete permanently",
                        on_click=LibraryState.execute_purge,
                        size="2",
                        variant="classic",
                        color_scheme="red",
                    ),
                    rx.button(
                        "Cancel",
                        on_click=LibraryState.cancel_purge,
                        size="2",
                        variant="outline",
                    ),
                    spacing="3",
                    justify="end",
                ),
                class_name="bg-[var(--surface-whisper)] p-6 rounded-xl border border-[var(--text-danger)] max-w-md w-full shadow-lg",
            ),
            class_name="fixed inset-0 z-50 flex items-center justify-center bg-black/40 backdrop-blur-sm px-4",
        ),
        rx.fragment(),
    )


def library() -> rx.Component:
    """The Library page route displaying tab categories and chat lifecycle records."""
    return app_shell(
        rx.box(
            rx.heading("Library", size="7", class_name="font-semibold tracking-tight mb-4"),
            rx.box(
                *[_tab_button(t, label) for t, label, _ in _TABS],
                role="tablist",
                class_name="flex items-center gap-1 mb-6",
                border_bottom="1px solid var(--border-default)",
            ),
            # Chat rows or empty state
            rx.cond(
                LibraryState.chats.length() > 0,
                rx.box(
                    rx.foreach(LibraryState.chats, _chat_row),
                    class_name="space-y-3 w-full",
                ),
                rx.match(
                    LibraryState.active_tab,
                    *[(t, _empty("inbox", msg)) for t, _, msg in _TABS],
                    _empty("inbox", "Nothing here yet."),
                ),
            ),
            # Purge confirmation overlay
            _purge_dialog(),
            class_name="w-full max-w-4xl mx-auto px-4 md:px-8 py-8",
        )
    )
