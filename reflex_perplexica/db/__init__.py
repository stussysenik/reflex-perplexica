"""SurrealDB layer — the only module allowed to speak SurrealQL.

Everything outside `db/` obtains persisted data through `db.repos.*` functions
that return Pydantic models.
"""

from __future__ import annotations

from reflex_perplexica.db.client import close_db, get_db, schema_sql

__all__ = ["close_db", "get_db", "schema_sql"]
