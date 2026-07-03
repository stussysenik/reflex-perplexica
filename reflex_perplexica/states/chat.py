"""Chat-surface state for `/c/{chat_id}`.

Owns the streamed research record for one chat: the block list, the streaming
phase, live ETA, and failure attribution. Populated in section 6, where `submit`
creates the chat, redirects here, and a background task polls the Temporal
workflow query, applying stream events through the `streamingAnswer` machine.
"""

from __future__ import annotations

import reflex as rx


class ChatState(rx.State):
    """Per-chat streamed record. Fields land with the streaming wiring (6.1)."""

    chat_id: str = ""
