"""Settings state — theme, default search mode, per-mode research config.

Populated in section 8: theme (system/light/dark) and default mode persist across
sessions; per-mode iteration cap and time budget are edited here and written to
SurrealDB `mode_config` (reset-to-default takes effect without a restart).
"""

from __future__ import annotations

import reflex as rx


class SettingsState(rx.State):
    """User preferences + mode config editing. Wired to the modes repo in 8.2."""

    theme: str = "system"
    default_mode: str = "balanced"
