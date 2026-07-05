"""Library state — coordinates list views and CRUD transitions (task 8.1)."""

from __future__ import annotations

from typing import Any

import reflex as rx

from reflex_perplexica.db.repos import chats as chats_repo
from reflex_perplexica.models.record import Chat, trash_days_remaining


class LibraryState(rx.State):
    """Manages the library lists, tab switching, and lifecycle row actions."""

    active_tab: str = "chats"
    chats: list[Chat] = []  # noqa: RUF012
    purge_confirm_id: str = ""

    @rx.event
    async def on_load(self) -> None:
        """Initial mount handler: purges expired trash and loads active tab chats."""
        await chats_repo.purge_expired()
        await self.load_tab(self.active_tab)

    @rx.event
    async def set_tab(self, tab: str) -> None:
        """Switches library view tabs and refreshes list from SurrealDB."""
        self.active_tab = tab
        await self.load_tab(tab)

    async def load_tab(self, tab: str) -> None:
        self.chats = await chats_repo.list_chats(tab)

    @rx.event
    async def toggle_bookmark(self, chat_id: str, is_bookmarked: bool) -> None:
        await chats_repo.bookmark(chat_id, not is_bookmarked)
        await self.load_tab(self.active_tab)

    @rx.event
    async def toggle_archive(self, chat_id: str, is_archived: bool) -> None:
        await chats_repo.archive(chat_id, not is_archived)
        await self.load_tab(self.active_tab)

    @rx.event
    async def move_to_trash(self, chat_id: str) -> None:
        await chats_repo.trash(chat_id)
        await self.load_tab(self.active_tab)

    @rx.event
    async def restore_chat(self, chat_id: str) -> None:
        await chats_repo.restore(chat_id)
        await self.load_tab(self.active_tab)

    @rx.event
    def confirm_purge(self, chat_id: str) -> None:
        self.purge_confirm_id = chat_id

    @rx.event
    def cancel_purge(self) -> None:
        self.purge_confirm_id = ""

    @rx.event
    async def execute_purge(self) -> None:
        if not self.purge_confirm_id:
            return
        await chats_repo.purge(self.purge_confirm_id)
        self.purge_confirm_id = ""
        await self.load_tab(self.active_tab)

    @rx.event
    def reopen_chat(self, chat_id: str) -> Any:
        return rx.redirect(f"/c/{chat_id}")

    @rx.var
    def trash_days(self) -> dict[str, int]:
        """Computed mapping of chat ID to remaining days in trash."""
        days = {}
        for c in self.chats:
            if c.trashed_at:
                days[c.id] = trash_days_remaining(c.trashed_at)
        return days
