"""Integration fixtures — bind the repo layer to a throwaway SurrealDB database.

Requires the dev stack (`docker compose -f deploy/docker-compose.dev.yml up -d`).
When SurrealDB is unreachable the whole integration suite skips rather than fails,
so `pytest` stays green on machines without the stack.
"""

from __future__ import annotations

import os
from collections.abc import AsyncIterator
from pathlib import Path

import pytest
import pytest_asyncio
from surrealdb import AsyncSurreal

import reflex_perplexica.db.client as client_mod

_SCHEMA = Path(client_mod.__file__).with_name("schema.surql").read_text(encoding="utf-8")
_URL = os.environ.get("SURREAL_URL", "ws://localhost:8000/rpc")


@pytest_asyncio.fixture
async def surreal_db() -> AsyncIterator[object]:
    """A connected client on a unique test database, wired into the repo layer."""
    db = AsyncSurreal(_URL)
    try:
        await db.connect()
        await db.signin({"username": "root", "password": "root"})
    except Exception as exc:
        pytest.skip(f"SurrealDB unreachable at {_URL}: {exc}")
    test_db = f"test_{os.getpid()}"
    await db.use("perplexica_test", test_db)
    await db.query(_SCHEMA)

    # Point the repo singleton at this connection for the duration of the test.
    client_mod._db = db
    client_mod._schema_applied = True
    try:
        yield db
    finally:
        await db.query("REMOVE DATABASE IF EXISTS " + test_db)
        await db.close()
        client_mod._db = None
        client_mod._schema_applied = False
