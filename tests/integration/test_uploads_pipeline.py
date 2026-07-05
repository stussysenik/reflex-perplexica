"""Integration tests for the uploads ingestion pipeline."""

from __future__ import annotations

import pytest

from reflex_perplexica.brain.providers import uploads as uploads_provider
from reflex_perplexica.db.repos import chats as chats_repo
from reflex_perplexica.db.repos import uploads as uploads_repo
from reflex_perplexica.models.record import UploadStatus


@pytest.mark.integration
@pytest.mark.asyncio
async def test_uploads_ingestion_pipeline(
    surreal_db: object, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Mock embed_texts to return deterministic 1024-dim dummy vectors
    async def mock_embed_texts(texts: list[str]) -> list[list[float]]:
        return [[0.1] * 1024 for _ in texts]

    monkeypatch.setattr(uploads_provider, "embed_texts", mock_embed_texts)

    # 1. Create a chat
    chat = await chats_repo.create_chat(title="Ingest test", mode="balanced")

    # 2. Ingest a simple txt file
    content = b"This is a test of the ingestion pipeline. It should parse, chunk, embed, and store the file in SurrealDB."
    upload = await uploads_provider.ingest_file(
        chat_id=chat.id,
        filename="test.txt",
        mime="text/plain",
        content=content,
    )

    # 3. Assert upload was processed and is ready
    assert upload.id
    assert upload.status == UploadStatus.ready
    assert upload.chunk_count > 0
    assert not upload.error

    # 4. Verify chunks are persisted and retrievable
    chunks = await uploads_repo.knn_search(chat.id, [0.1] * 1024, k=1)
    assert len(chunks) == 1
    assert "ingestion pipeline" in chunks[0].content

    # 5. Verify has_ready_uploads returns True
    has_uploads = await uploads_repo.has_ready_uploads(chat.id)
    assert has_uploads is True
