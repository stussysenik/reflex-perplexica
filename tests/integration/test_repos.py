"""Repository behavior against a real SurrealDB: CRUD, lifecycle, KNN, purge."""

from __future__ import annotations

import pytest
from surrealdb import RecordID

from reflex_perplexica.db.repos import chats, modes, shares, uploads
from reflex_perplexica.models.blocks import SourceBlock, TextBlock
from reflex_perplexica.models.record import (
    DEFAULT_MODE_CONFIGS,
    Message,
    Role,
    UploadChunk,
    UploadStatus,
)

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


async def test_chat_crud_and_message_persistence(surreal_db: object) -> None:
    chat = await chats.create_chat(title="Q1", mode="balanced")
    assert chat.id and chat.created_at is not None

    await chats.add_message(chat.id, Message(role=Role.user, query="hi"))
    await chats.add_message(
        chat.id,
        Message(
            role=Role.assistant,
            query="hi",
            blocks=[TextBlock(content="hello [1]")],
            sources=[SourceBlock(index=1, title="T", url="http://x")],
        ),
    )
    loaded = await chats.get_chat(chat.id)
    assert loaded is not None
    assert len(loaded.messages) == 2
    assert loaded.messages[1].blocks[0].content == "hello [1]"  # type: ignore[union-attr]
    assert loaded.messages[1].sources[0].url == "http://x"


async def test_remove_last_assistant_message(surreal_db: object) -> None:
    chat = await chats.create_chat(title="regen")
    await chats.add_message(chat.id, Message(role=Role.user, query="q"))
    await chats.add_message(
        chat.id, Message(role=Role.assistant, blocks=[TextBlock(content="first")])
    )

    await chats.remove_last_assistant_message(chat.id)

    loaded = await chats.get_chat(chat.id)
    assert loaded is not None
    # Only the user turn remains, ready for a fresh regeneration attempt.
    assert [m.role for m in loaded.messages] == [Role.user]

    # Idempotent-ish: with no assistant turn left, it is a safe no-op.
    await chats.remove_last_assistant_message(chat.id)
    again = await chats.get_chat(chat.id)
    assert again is not None and len(again.messages) == 1


async def test_library_lifecycle_timestamps(surreal_db: object) -> None:
    chat = await chats.create_chat(title="lifecycle")
    await chats.bookmark(chat.id)
    assert (await chats.list_chats("bookmarks"))[0].id == chat.id
    await chats.archive(chat.id)
    assert (await chats.list_chats("archive"))[0].id == chat.id
    await chats.trash(chat.id)
    assert any(c.id == chat.id for c in await chats.list_chats("trash"))
    assert all(c.id != chat.id for c in await chats.list_chats("chats"))
    await chats.restore(chat.id)
    restored = await chats.get_chat(chat.id)
    assert restored is not None and restored.trashed_at is None


async def test_knn_chunk_search(surreal_db: object) -> None:
    chat = await chats.create_chat()
    up = await uploads.create_upload(chat.id, "doc.txt", "text/plain")

    # Three orthogonal-ish 1024-dim vectors; query matches the first.
    def vec(lead: float) -> list[float]:
        v = [0.0] * 1024
        v[0] = lead
        v[1] = 1.0 - lead
        return v

    await uploads.add_chunks(
        chat.id,
        up.id,
        [
            UploadChunk(
                upload_id=up.id, chat_id=chat.id, ordinal=0, content="match", embedding=vec(1.0)
            ),
            UploadChunk(
                upload_id=up.id, chat_id=chat.id, ordinal=1, content="other", embedding=vec(0.0)
            ),
        ],
    )
    await uploads.set_status(up.id, UploadStatus.ready, chunk_count=2)
    hits = await uploads.knn_search(chat.id, vec(1.0), k=1)
    assert hits and hits[0].content == "match"
    assert await uploads.has_ready_uploads(chat.id) is True


async def test_purge_expired(surreal_db: object) -> None:
    chat = await chats.create_chat(title="old-trash")
    await chats.trash(chat.id)
    # Backdate trashed_at beyond the retention window (setup-only raw write).
    await surreal_db.query(  # type: ignore[attr-defined]
        "UPDATE $c SET trashed_at = time::now() - 40d", {"c": RecordID("chat", chat.id)}
    )
    purged = await chats.purge_expired()
    assert purged >= 1
    assert await chats.get_chat(chat.id) is None


async def test_share_round_trip(surreal_db: object) -> None:
    chat = await chats.create_chat(title="share me")
    msg = await chats.add_message(
        chat.id,
        Message(
            role=Role.assistant,
            query="q?",
            blocks=[TextBlock(content="a [1]")],
            sources=[SourceBlock(index=1, title="T", url="http://x")],
        ),
    )
    slug = await shares.create_share(chat.id, msg.id)
    view = await shares.get_share(slug)
    assert view is not None and view.query == "q?"
    assert view.sources[0].url == "http://x"


async def test_mode_config_edit_and_reset(surreal_db: object) -> None:
    assert (await modes.get_mode("balanced")).max_iterations == 6
    await modes.update_mode("balanced", max_iterations=10, time_budget_ms=20000)
    assert (await modes.get_mode("balanced")).max_iterations == 10
    await modes.reset_mode("balanced")
    assert (await modes.get_mode("balanced")).max_iterations == DEFAULT_MODE_CONFIGS[
        "balanced"
    ].max_iterations
