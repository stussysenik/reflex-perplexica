"""Upload + chunk repository, including HNSW KNN vector search."""

from __future__ import annotations

from typing import Any

from surrealdb import RecordID

from reflex_perplexica.db.client import get_db
from reflex_perplexica.db.repos._common import key, one, rows, to_dt
from reflex_perplexica.models.record import Upload, UploadChunk, UploadStatus


def _row_to_upload(row: dict[str, Any]) -> Upload:
    return Upload(
        id=key(row.get("id")),
        chat_id=key(row.get("chat")),
        filename=row.get("filename", ""),
        mime=row.get("mime", ""),
        status=UploadStatus(row.get("status", "uploading")),
        chunk_count=int(row.get("chunk_count", 0)),
        error=row.get("error", ""),
        created_at=to_dt(row.get("created_at")),
    )


async def create_upload(chat_id: str, filename: str, mime: str) -> Upload:
    db = await get_db()
    row = one(
        await db.query(
            "CREATE upload SET chat = $c, filename = $f, mime = $m, status = 'uploading'",
            {"c": RecordID("chat", chat_id), "f": filename, "m": mime},
        )
    )
    assert row is not None
    return _row_to_upload(row)


async def set_status(
    upload_id: str, status: UploadStatus, *, chunk_count: int | None = None, error: str = ""
) -> None:
    db = await get_db()
    await db.query(
        "UPDATE $u SET status = $s, error = $e"
        + (", chunk_count = $n" if chunk_count is not None else ""),
        {"u": RecordID("upload", upload_id), "s": status.value, "e": error, "n": chunk_count or 0},
    )


async def add_chunks(chat_id: str, upload_id: str, chunks: list[UploadChunk]) -> int:
    """Bulk-insert embedded chunks. Returns the number stored."""
    db = await get_db()
    payload = [
        {
            "upload": RecordID("upload", upload_id),
            "chat": RecordID("chat", chat_id),
            "ordinal": c.ordinal,
            "content": c.content,
            "embedding": c.embedding,
        }
        for c in chunks
    ]
    if not payload:
        return 0
    await db.insert("upload_chunk", payload)
    return len(payload)


async def knn_search(chat_id: str, embedding: list[float], k: int = 5) -> list[UploadChunk]:
    """Return the k most cosine-similar chunks for a chat via the HNSW index."""
    db = await get_db()
    # HNSW KNN is `<|K,EF|>` (literal ints only — parameters are a parse error;
    # bare `<|K|>` silently matches nothing on an HNSW index). The index scans
    # before the chat filter, so over-fetch candidates and trim to k after.
    kk = max(int(k) * 8, 40)
    result = await db.query(
        "SELECT *, vector::distance::knn() AS dist FROM upload_chunk "
        f"WHERE chat = $c AND embedding <|{kk},{kk}|> $q ORDER BY dist ASC LIMIT {int(k)}",
        {"c": RecordID("chat", chat_id), "q": embedding},
    )
    out: list[UploadChunk] = []
    for row in rows(result):
        out.append(
            UploadChunk(
                id=key(row.get("id")),
                upload_id=key(row.get("upload")),
                chat_id=key(row.get("chat")),
                ordinal=int(row.get("ordinal", 0)),
                content=row.get("content", ""),
                embedding=list(row.get("embedding", []) or []),
            )
        )
    return out


async def list_uploads(chat_id: str) -> list[Upload]:
    db = await get_db()
    result = await db.query(
        "SELECT * FROM upload WHERE chat = $c ORDER BY created_at ASC",
        {"c": RecordID("chat", chat_id)},
    )
    return [_row_to_upload(r) for r in rows(result)]


async def has_ready_uploads(chat_id: str) -> bool:
    """Whether the chat has at least one fully-ingested upload (gates uploads_search)."""
    db = await get_db()
    row = one(
        await db.query(
            "SELECT count() AS n FROM upload WHERE chat = $c AND status = 'ready' GROUP ALL",
            {"c": RecordID("chat", chat_id)},
        )
    )
    return bool(row and int(row.get("n", 0)) > 0)
