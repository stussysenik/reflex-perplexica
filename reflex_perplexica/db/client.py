"""SurrealDB connection management and idempotent schema application.

A single connected client per process (web and worker each hold their own),
created lazily and guarded by a lock. `apply_schema` runs `schema.surql` — every
statement is `IF NOT EXISTS` / seed-if-absent, so a fresh database self-initializes
and an existing one is untouched (including runtime-edited mode configs).
"""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

from surrealdb import AsyncSurreal

from reflex_perplexica.config import get_settings

_SCHEMA_PATH = Path(__file__).with_name("schema.surql")

_db: Any | None = None
_lock = asyncio.Lock()
_schema_applied = False


async def _connect() -> Any:
    settings = get_settings()
    db: Any = AsyncSurreal(settings.surreal_url)
    await db.connect()
    await db.signin({"username": settings.surreal_user, "password": settings.surreal_pass})
    await db.use(settings.surreal_namespace, settings.surreal_database)
    return db


async def get_db() -> Any:
    """Return the process-wide connected client, applying the schema on first use."""
    global _db, _schema_applied
    async with _lock:
        if _db is None:
            _db = await _connect()
        if not _schema_applied:
            await _apply_schema(_db)
            _schema_applied = True
    return _db


async def _apply_schema(db: Any) -> None:
    surql = _SCHEMA_PATH.read_text(encoding="utf-8")
    await db.query(surql)


async def close_db() -> None:
    """Close the connection (used by tests and graceful shutdown)."""
    global _db, _schema_applied
    async with _lock:
        if _db is not None:
            await _db.close()
            _db = None
            _schema_applied = False


def schema_sql() -> str:
    """The raw schema text — exposed for tests without a live connection."""
    return _SCHEMA_PATH.read_text(encoding="utf-8")
