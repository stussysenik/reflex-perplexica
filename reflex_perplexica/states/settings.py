"""Settings state — theme, default search mode, per-mode research budgets."""

from __future__ import annotations

from typing import Any

import reflex as rx

from reflex_perplexica.db.repos import modes as modes_repo


class SettingsState(rx.State):
    """User preferences and SurrealDB research mode budgets state."""

    theme: str = "system"
    default_mode: str = "balanced"

    # Per-mode config inputs
    speed_max_iterations: int = 2
    speed_time_budget_ms: int = 7000

    balanced_max_iterations: int = 6
    balanced_time_budget_ms: int = 16000

    quality_max_iterations: int = 25
    quality_time_budget_ms: int = 35000

    async def _load_budgets(self) -> None:
        """Helper to load settings from DB without rx.event wrapper."""
        # Speed mode
        speed = await modes_repo.get_mode("speed")
        self.speed_max_iterations = speed.max_iterations
        self.speed_time_budget_ms = speed.time_budget_ms

        # Balanced mode
        balanced = await modes_repo.get_mode("balanced")
        self.balanced_max_iterations = balanced.max_iterations
        self.balanced_time_budget_ms = balanced.time_budget_ms

        # Quality mode
        quality = await modes_repo.get_mode("quality")
        self.quality_max_iterations = quality.max_iterations
        self.quality_time_budget_ms = quality.time_budget_ms

    @rx.event
    async def on_load(self) -> None:
        """Loads per-mode configuration budgets from SurrealDB."""
        await self._load_budgets()

    @rx.event
    def set_speed_iter(self, val: str) -> None:
        try:
            self.speed_max_iterations = int(val)
        except ValueError:
            pass

    @rx.event
    def set_speed_budget(self, val: str) -> None:
        try:
            self.speed_time_budget_ms = int(val)
        except ValueError:
            pass

    @rx.event
    def set_balanced_iter(self, val: str) -> None:
        try:
            self.balanced_max_iterations = int(val)
        except ValueError:
            pass

    @rx.event
    def set_balanced_budget(self, val: str) -> None:
        try:
            self.balanced_time_budget_ms = int(val)
        except ValueError:
            pass

    @rx.event
    def set_quality_iter(self, val: str) -> None:
        try:
            self.quality_max_iterations = int(val)
        except ValueError:
            pass

    @rx.event
    def set_quality_budget(self, val: str) -> None:
        try:
            self.quality_time_budget_ms = int(val)
        except ValueError:
            pass

    @rx.event
    async def save_mode(self, mode: str) -> Any:
        """Saves target mode edits directly into SurrealDB."""
        if mode == "speed":
            await modes_repo.update_mode(
                "speed",
                max_iterations=self.speed_max_iterations,
                time_budget_ms=self.speed_time_budget_ms,
            )
        elif mode == "balanced":
            await modes_repo.update_mode(
                "balanced",
                max_iterations=self.balanced_max_iterations,
                time_budget_ms=self.balanced_time_budget_ms,
            )
        elif mode == "quality":
            await modes_repo.update_mode(
                "quality",
                max_iterations=self.quality_max_iterations,
                time_budget_ms=self.quality_time_budget_ms,
            )
        return rx.toast(f"Saved {mode} configuration")

    @rx.event
    async def reset_mode(self, mode: str) -> Any:
        """Resets target mode parameters to system defaults."""
        await modes_repo.reset_mode(mode)
        # Reload configs
        await self._load_budgets()
        return rx.toast(f"Reset {mode} configuration to default")

    @rx.event
    def change_theme(self, theme: str) -> Any:
        self.theme = theme
        # Also triggers color mode switch in Reflex
        return rx.set_color_mode(theme)  # type: ignore[attr-defined]
