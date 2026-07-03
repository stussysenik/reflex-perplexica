"""Shell chrome state — the nav frame shared by every page."""

from __future__ import annotations

import reflex as rx


class UIState(rx.State):
    """Derives the active nav route from the router for the shell chrome."""

    @rx.var
    def current_path(self) -> str:
        return self.router.page.path
