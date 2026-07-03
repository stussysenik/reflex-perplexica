"""Discover state — curated topic rubrics whose prompt cards start new chats.

Populated in section 8, where activating a prompt card creates a chat and
navigates to `/c/{chat_id}` researching that prompt.
"""

from __future__ import annotations

import reflex as rx


class DiscoverState(rx.State):
    """Discover surface. Prompt-card dispatch wired in 8.2."""
