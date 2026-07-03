"""Shared row↔model mapping helpers. SurrealQL stays inside db/repos/."""

from __future__ import annotations

from datetime import datetime
from typing import Any


def key(record_id: Any) -> str:
    """Bare record key from a SurrealDB RecordID / string (`chat:abc` → `abc`)."""
    if record_id is None:
        return ""
    rid = getattr(record_id, "id", None)
    if rid is not None:
        return str(rid)
    text = str(record_id)
    return text.split(":", 1)[1] if ":" in text else text


def to_dt(value: Any) -> datetime | None:
    """Coerce a SurrealDB datetime (native or wrapper) to a stdlib datetime."""
    if value is None:
        return None
    if isinstance(value, datetime):
        return value
    iso = getattr(value, "isoformat", None)
    if callable(iso):
        parsed = iso()
        if isinstance(parsed, datetime):
            return parsed
        value = parsed
    return datetime.fromisoformat(str(value).replace("Z", "+00:00"))


def one(result: Any) -> dict[str, Any] | None:
    """Normalize a SELECT/CREATE result to a single row dict (or None)."""
    if result is None:
        return None
    if isinstance(result, list):
        return result[0] if result else None
    return result if isinstance(result, dict) else None


def rows(result: Any) -> list[dict[str, Any]]:
    """Normalize a SELECT result to a list of row dicts."""
    if result is None:
        return []
    if isinstance(result, list):
        return [r for r in result if isinstance(r, dict)]
    return [result] if isinstance(result, dict) else []
