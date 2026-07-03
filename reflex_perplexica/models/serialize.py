"""Portable JSON export/import of a chat's sovereign record.

Lossless: the typed-block discriminated union and sources survive the round-trip
via Pydantic. Wrapped in a small versioned envelope so the format can evolve.
"""

from __future__ import annotations

from typing import Any

from reflex_perplexica.models.record import Chat

EXPORT_VERSION = 1


def chat_to_json(chat: Chat) -> dict[str, Any]:
    """Serialize a chat (query, typed answer blocks, sources) to portable JSON."""
    return {"version": EXPORT_VERSION, "chat": chat.model_dump(mode="json")}


def chat_from_json(data: dict[str, Any]) -> Chat:
    """Reconstruct a Chat from `chat_to_json` output."""
    version = data.get("version")
    if version != EXPORT_VERSION:
        raise ValueError(f"unsupported export version: {version!r}")
    return Chat.model_validate(data["chat"])
