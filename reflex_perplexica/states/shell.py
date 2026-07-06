"""Shell chrome state — the nav frame and ⌘K command workspace shared by every page."""

from __future__ import annotations

from typing import Any

import reflex as rx

from reflex_perplexica.db.repos import chats as chats_repo
from reflex_perplexica.states.settings import SettingsState

_STATIC_COMMANDS: list[dict[str, str]] = [
    {"id": "new-chat", "label": "New chat", "hint": "Start a fresh search", "group": "Actions"},
    {"id": "toggle-theme", "label": "Toggle theme", "hint": "Light / dark", "group": "Actions"},
    {"id": "go-home", "label": "Go to Search", "group": "Navigate"},
    {"id": "go-discover", "label": "Go to Discover", "group": "Navigate"},
    {"id": "go-library", "label": "Go to Library", "group": "Navigate"},
    {"id": "go-graph", "label": "Go to Graph", "group": "Navigate"},
    {"id": "go-settings", "label": "Go to Settings", "group": "Navigate"},
    {"id": "mode-speed", "label": "Default mode: Speed", "hint": "~7s", "group": "Mode"},
    {"id": "mode-balanced", "label": "Default mode: Balanced", "hint": "~16s", "group": "Mode"},
    {"id": "mode-quality", "label": "Default mode: Quality", "hint": "~35s", "group": "Mode"},
]

_NAV_TARGETS: dict[str, str] = {
    "go-home": "/",
    "go-discover": "/discover",
    "go-library": "/library",
    "go-graph": "/graph",
    "go-settings": "/settings",
}

_RECENT_LIMIT = 5


class UIState(rx.State):
    """Active-route derivation plus the command palette's open state and registry."""

    palette_open: bool = False
    palette_commands: list[dict[str, str]] = []  # noqa: RUF012

    @rx.var
    def current_path(self) -> str:
        return self.router.page.path

    @rx.event
    async def open_palette(self) -> None:
        commands = list(_STATIC_COMMANDS)
        try:
            chats = await chats_repo.list_chats("chats")
            commands += [
                {
                    "id": f"chat:{c.id}",
                    "label": c.title or "Untitled chat",
                    "group": "Recent",
                }
                for c in chats[:_RECENT_LIMIT]
            ]
        except Exception:
            pass  # palette must open even when the record store is unreachable
        self.palette_commands = commands
        self.palette_open = True

    @rx.event
    def close_palette(self) -> None:
        self.palette_open = False

    @rx.event
    async def execute_command(self, command_id: str) -> Any:
        self.palette_open = False
        if command_id == "new-chat":
            return rx.redirect("/")
        if command_id in _NAV_TARGETS:
            return rx.redirect(_NAV_TARGETS[command_id])
        if command_id == "toggle-theme":
            return rx.toggle_color_mode
        if command_id.startswith("mode-"):
            mode = command_id.removeprefix("mode-")
            settings = await self.get_state(SettingsState)
            settings.default_mode = mode
            return rx.toast(f"Default mode set to {mode}")
        if command_id.startswith("chat:"):
            return rx.redirect(f"/c/{command_id.removeprefix('chat:')}")
        return None
