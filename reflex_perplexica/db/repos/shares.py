"""Shared-link repository — read-only `/s/{slug}` snapshots of one answer."""

from __future__ import annotations

import secrets

from pydantic import TypeAdapter
from surrealdb import RecordID

from reflex_perplexica.db.client import get_db
from reflex_perplexica.db.repos._common import key, one, to_dt
from reflex_perplexica.models.blocks import Block, SourceBlock
from reflex_perplexica.models.record import Message, Role

_blocks_adapter: TypeAdapter[list[Block]] = TypeAdapter(list[Block])
_sources_adapter: TypeAdapter[list[SourceBlock]] = TypeAdapter(list[SourceBlock])


async def create_share(chat_id: str, message_id: str) -> str:
    """Create (or reuse) a share for an assistant message; return its slug."""
    db = await get_db()
    existing = one(
        await db.query(
            "SELECT id FROM shared_link WHERE message = $m LIMIT 1",
            {"m": RecordID("message", message_id)},
        )
    )
    if existing is not None:
        return key(existing.get("id"))
    slug = secrets.token_urlsafe(8)
    await db.query(
        "CREATE type::thing('shared_link', $slug) SET chat = $c, message = $m",
        {
            "slug": slug,
            "c": RecordID("chat", chat_id),
            "m": RecordID("message", message_id),
        },
    )
    return slug


async def get_share(slug: str) -> Message | None:
    """Resolve a slug to its assistant message (query + answer + sources)."""
    db = await get_db()
    link = one(await db.query("SELECT * FROM $s", {"s": RecordID("shared_link", slug)}))
    if link is None:
        return None
    row = one(await db.query("SELECT * FROM $m", {"m": link.get("message")}))
    if row is None:
        return None
    return Message(
        id=key(row.get("id")),
        role=Role(row.get("role", "assistant")),
        query=row.get("query", ""),
        blocks=_blocks_adapter.validate_python(row.get("blocks", []) or []),
        sources=_sources_adapter.validate_python(row.get("sources", []) or []),
        created_at=to_dt(row.get("created_at")),
    )
