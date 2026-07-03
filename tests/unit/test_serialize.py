"""Export/import round-trip and trash-countdown math — pure, no database."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from reflex_perplexica.models.blocks import SourceBlock, SuggestionBlock, TextBlock
from reflex_perplexica.models.record import (
    TRASH_RETENTION_DAYS,
    Chat,
    Message,
    Role,
    trash_days_remaining,
)
from reflex_perplexica.models.serialize import chat_from_json, chat_to_json


def _sample_chat() -> Chat:
    return Chat(
        id="abc",
        title="Solid-state batteries",
        mode="quality",
        messages=[
            Message(role=Role.user, query="latest solid-state battery advances?"),
            Message(
                role=Role.assistant,
                query="latest solid-state battery advances?",
                blocks=[
                    TextBlock(content="Big gains in 2025 [1]."),
                    SuggestionBlock(questions=["What about cost?", "Which OEMs?"]),
                ],
                sources=[SourceBlock(index=1, title="Nature", url="https://nature.com/x")],
            ),
        ],
    )


def test_export_import_round_trip_preserves_blocks() -> None:
    original = _sample_chat()
    restored = chat_from_json(chat_to_json(original))
    assert restored.title == original.title
    assert restored.mode == original.mode
    # Typed blocks (discriminated union) survive intact.
    assert restored.messages[1].blocks == original.messages[1].blocks
    assert restored.messages[1].sources == original.messages[1].sources


def test_trash_countdown() -> None:
    now = datetime(2026, 7, 2, tzinfo=UTC)
    just_trashed = now - timedelta(days=1)
    assert trash_days_remaining(just_trashed, now=now) == TRASH_RETENTION_DAYS - 1
    expired = now - timedelta(days=TRASH_RETENTION_DAYS + 5)
    assert trash_days_remaining(expired, now=now) == 0
