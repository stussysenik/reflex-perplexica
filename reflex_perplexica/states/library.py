"""Library state — the four lifecycle tabs (Chats / Bookmarks / Archive / Trash).

Populated in section 8, where it reads from `db/repos/chats.py`, orders by
recency, drives row actions (bookmark/archive/trash/restore/purge), and surfaces
the trash countdown before purge.
"""

from __future__ import annotations

import reflex as rx


class LibraryState(rx.State):
    """Library lifecycle view. Wired to the chats repo in 8.1."""

    active_tab: str = "chats"
