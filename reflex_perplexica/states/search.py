"""Search-composer state: query text and the selected optimization mode."""

from __future__ import annotations

from typing import Any

import reflex as rx

from reflex_perplexica.db.repos import chats as chats_repo
from reflex_perplexica.models.record import Message, Role

# Optimization modes mirror the reference's Speed / Balanced / Quality and the
# design-system `ITERATION_BUDGET` (speed=2, balanced=6, quality=25). The ms
# figures are the soft time budgets; both are runtime-editable via Settings and
# authoritative in SurrealDB `mode_config` (see states/settings.py).
MODES: list[dict[str, str]] = [
    {"id": "speed", "label": "Speed", "eta": "~7s", "hint": "Fast, focused answer"},
    {"id": "balanced", "label": "Balanced", "eta": "~16s", "hint": "A solid, well-sourced answer"},
    {"id": "quality", "label": "Quality", "eta": "~35s", "hint": "Deep, thorough research"},
]


class SearchState(rx.State):
    """The search composer: query text and the selected optimization mode."""

    query: str = ""
    mode: str = "balanced"

    @rx.event
    def set_query(self, value: str) -> None:
        self.query = value

    @rx.event
    def set_mode(self, mode: str) -> None:
        self.mode = mode

    async def _execute_submit(self) -> Any | None:
        query_text = self.query.strip()
        if not query_text:
            return None
        self.query = ""
        chat = await chats_repo.create_chat(title=query_text[:60], mode=self.mode)
        await chats_repo.add_message(
            chat.id,
            Message(role=Role.user, query=query_text),
        )
        return rx.redirect(f"/c/{chat.id}")

    @rx.event
    async def submit(self) -> Any | None:
        """Creates a chat, redirects to the /c/{chat_id} route, and starts research."""
        return await self._execute_submit()

    @rx.event
    async def on_load(self) -> Any | None:
        """Extracts search query from URL params (e.g. /?q=...) and auto-submits."""
        q = self.router.page.params.get("q")
        if q:
            self.query = q
            return await self._execute_submit()
        return None
