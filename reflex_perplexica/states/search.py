"""Search-composer state: query text and the selected optimization mode.

The `submit` handler is rewired in section 6 (chat surface) to create a chat,
redirect to `/c/{chat_id}`, and start the Temporal research workflow. Until then
it keeps the composer interactive so the shell renders and the round-trip is
provable.
"""

from __future__ import annotations

import reflex as rx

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

    @rx.event
    def submit(self):
        """Placeholder until section 6 wires chat creation + streaming."""
        if not self.query.strip():
            return
        return rx.toast(f"[{self.mode}] {self.query.strip()}")
