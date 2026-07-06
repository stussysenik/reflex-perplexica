"""Chat + message repository and Library lifecycle. Returns Pydantic models."""

from __future__ import annotations

from typing import Any

from pydantic import TypeAdapter
from surrealdb import RecordID

from reflex_perplexica.db.client import get_db
from reflex_perplexica.db.repos._common import key, one, rows, to_dt
from reflex_perplexica.models.blocks import Block, SourceBlock
from reflex_perplexica.models.record import TRASH_RETENTION_DAYS, Chat, Message, Role
from reflex_perplexica.models.serialize import chat_from_json, chat_to_json

_blocks_adapter: TypeAdapter[list[Block]] = TypeAdapter(list[Block])
_sources_adapter: TypeAdapter[list[SourceBlock]] = TypeAdapter(list[SourceBlock])

# Library tab → WHERE predicate over lifecycle timestamps.
_TAB_FILTERS: dict[str, str] = {
    "chats": "trashed_at IS NONE AND archived_at IS NONE",
    "bookmarks": "trashed_at IS NONE AND bookmarked_at IS NOT NONE",
    "archive": "trashed_at IS NONE AND archived_at IS NOT NONE",
    "trash": "trashed_at IS NOT NONE",
}


def _row_to_chat(row: dict[str, Any], *, messages: list[Message] | None = None) -> Chat:
    return Chat(
        id=key(row.get("id")),
        title=row.get("title", ""),
        mode=row.get("mode", "balanced"),
        upload_ids=list(row.get("upload_ids", []) or []),
        messages=messages or [],
        created_at=to_dt(row.get("created_at")),
        updated_at=to_dt(row.get("updated_at")),
        bookmarked_at=to_dt(row.get("bookmarked_at")),
        archived_at=to_dt(row.get("archived_at")),
        trashed_at=to_dt(row.get("trashed_at")),
    )


def _row_to_message(row: dict[str, Any]) -> Message:
    return Message(
        id=key(row.get("id")),
        role=Role(row.get("role", "assistant")),
        query=row.get("query", ""),
        blocks=_blocks_adapter.validate_python(row.get("blocks", []) or []),
        sources=_sources_adapter.validate_python(row.get("sources", []) or []),
        created_at=to_dt(row.get("created_at")),
    )


async def create_chat(title: str = "", mode: str = "balanced") -> Chat:
    db = await get_db()
    row = one(await db.query("CREATE chat SET title = $t, mode = $m", {"t": title, "m": mode}))
    assert row is not None
    return _row_to_chat(row)


async def get_chat(chat_id: str) -> Chat | None:
    db = await get_db()
    cid = RecordID("chat", chat_id)
    chat_row = one(await db.query("SELECT * FROM $c", {"c": cid}))
    if chat_row is None:
        return None
    msg_rows = rows(
        await db.query("SELECT * FROM message WHERE chat = $c ORDER BY created_at ASC", {"c": cid})
    )
    return _row_to_chat(chat_row, messages=[_row_to_message(m) for m in msg_rows])


async def list_chats(tab: str = "chats") -> list[Chat]:
    db = await get_db()
    where = _TAB_FILTERS.get(tab, _TAB_FILTERS["chats"])
    result = await db.query(f"SELECT * FROM chat WHERE {where} ORDER BY updated_at DESC")
    return [_row_to_chat(r) for r in rows(result)]


async def set_title(chat_id: str, title: str) -> None:
    db = await get_db()
    await db.query("UPDATE $c SET title = $t", {"c": RecordID("chat", chat_id), "t": title})


async def add_upload_id(chat_id: str, upload_id: str) -> None:
    db = await get_db()
    await db.query(
        "UPDATE $c SET upload_ids += $u", {"c": RecordID("chat", chat_id), "u": upload_id}
    )


async def add_message(chat_id: str, message: Message) -> Message:
    db = await get_db()
    row = one(
        await db.query(
            "CREATE message SET chat = $c, role = $r, query = $q, blocks = $b, sources = $s",
            {
                "c": RecordID("chat", chat_id),
                "r": message.role.value,
                "q": message.query,
                "b": [b.model_dump(mode="json") for b in message.blocks],
                "s": [s.model_dump(mode="json") for s in message.sources],
            },
        )
    )
    assert row is not None
    # Touch the chat so recency ordering reflects the new turn.
    await db.query("UPDATE $c SET title = title", {"c": RecordID("chat", chat_id)})
    return _row_to_message(row)


async def remove_last_assistant_message(chat_id: str) -> None:
    """Delete the most recent assistant turn (used by Regenerate)."""
    db = await get_db()
    cid = RecordID("chat", chat_id)
    row = one(
        await db.query(
            "SELECT * FROM message WHERE chat = $c AND role = 'assistant' "
            "ORDER BY created_at DESC LIMIT 1",
            {"c": cid},
        )
    )
    if row is not None:
        await db.query("DELETE $m", {"m": row["id"]})


async def _set_lifecycle(chat_id: str, field: str, *, now: bool) -> None:
    db = await get_db()
    value = "time::now()" if now else "NONE"
    await db.query(f"UPDATE $c SET {field} = {value}", {"c": RecordID("chat", chat_id)})


async def bookmark(chat_id: str, on: bool = True) -> None:
    await _set_lifecycle(chat_id, "bookmarked_at", now=on)


async def archive(chat_id: str, on: bool = True) -> None:
    await _set_lifecycle(chat_id, "archived_at", now=on)


async def trash(chat_id: str) -> None:
    await _set_lifecycle(chat_id, "trashed_at", now=True)


async def restore(chat_id: str) -> None:
    await _set_lifecycle(chat_id, "trashed_at", now=False)


async def purge(chat_id: str) -> None:
    """Hard-delete a chat and everything hanging off it."""
    db = await get_db()
    cid = RecordID("chat", chat_id)
    await db.query(
        "DELETE upload_chunk WHERE chat = $c;"
        "DELETE upload WHERE chat = $c;"
        "DELETE shared_link WHERE chat = $c;"
        "DELETE message WHERE chat = $c;"
        "DELETE $c;",
        {"c": cid},
    )


async def export_chat(chat_id: str) -> dict[str, Any] | None:
    """Fetch a chat with messages and serialize it to portable JSON."""
    chat = await get_chat(chat_id)
    if chat is None:
        return None
    return chat_to_json(chat)


async def import_chat(data: dict[str, Any]) -> Chat:
    """Reconstruct a chat (and its messages) from exported JSON into a new record."""
    source = chat_from_json(data)
    created = await create_chat(title=source.title, mode=source.mode)
    for msg in source.messages:
        await add_message(created.id, msg)
    imported = await get_chat(created.id)
    assert imported is not None
    return imported


async def purge_expired() -> int:
    """Purge every chat trashed more than TRASH_RETENTION_DAYS ago. Returns count.

    Deletes dependents in the same pass. `30d` is a SurrealDB duration literal.
    """
    db = await get_db()
    # SELECT VALUE returns a bare list of RecordIDs, not row dicts.
    result = await db.query(
        f"SELECT VALUE id FROM chat "
        f"WHERE trashed_at IS NOT NONE AND trashed_at < time::now() - {TRASH_RETENTION_DAYS}d"
    )
    ids = [key(r) for r in result] if isinstance(result, list) else []
    for chat_id in ids:
        await purge(chat_id)
    return len(ids)


async def get_chat_graph_data() -> dict[str, list[dict[str, Any]]]:
    """Retrieve active (non-trashed) chats, parse keywords/citations, and return node-link JSON."""
    from collections import defaultdict
    from urllib.parse import urlparse

    db = await get_db()
    chat_rows = rows(await db.query("SELECT * FROM chat WHERE trashed_at IS NONE"))
    chats = [_row_to_chat(r) for r in chat_rows]

    if not chats:
        return {"nodes": [], "edges": []}

    chat_ids = [RecordID("chat", c.id) for c in chats]
    msg_rows = rows(await db.query("SELECT * FROM message WHERE chat IN $ids", {"ids": chat_ids}))

    chat_messages = defaultdict(list)
    for m in msg_rows:
        chat_id = key(m.get("chat"))
        chat_messages[chat_id].append(_row_to_message(m))

    STOP_WORDS = {
        "the",
        "and",
        "a",
        "of",
        "to",
        "in",
        "is",
        "that",
        "it",
        "on",
        "for",
        "with",
        "as",
        "was",
        "what",
        "how",
        "why",
        "who",
        "where",
        "which",
        "about",
        "this",
        "an",
        "but",
        "by",
        "if",
        "or",
        "so",
        "up",
        "out",
        "at",
    }

    nodes = []
    edges = []
    added_nodes = set()
    edge_pairs = set()

    for c in chats:
        c_id = c.id
        # Size node based on message count + base size
        val = len(chat_messages[c_id]) + 3
        nodes.append(
            {
                "id": c_id,
                "label": c.title or "Untitled Chat",
                "title": f"Chat: {c.title or 'Untitled'}",
                "group": "chat",
                "val": val,
            }
        )

        # Extract keywords from title
        title_words = [
            w.strip("?,.:;!\"'()-_").lower()
            for w in (c.title or "").split()
            if w.strip("?,.:;!\"'()-_").lower() not in STOP_WORDS
            and len(w.strip("?,.:;!\"'()-_")) > 3
        ]

        # Take up to 3 most relevant keywords
        for kw in title_words[:3]:
            kw_id = f"kw:{kw}"
            if kw_id not in added_nodes:
                nodes.append(
                    {
                        "id": kw_id,
                        "label": kw.capitalize(),
                        "title": f"Topic: {kw.capitalize()}",
                        "group": "topic",
                        "val": 1.5,
                    }
                )
                added_nodes.add(kw_id)

            edge_key = (c_id, kw_id)
            if edge_key not in edge_pairs:
                edges.append({"from": c_id, "to": kw_id})
                edge_pairs.add(edge_key)

        # Extract source domains from messages
        for msg in chat_messages[c_id]:
            for src in msg.sources:
                if not src.url:
                    continue
                try:
                    parsed = urlparse(src.url)
                    domain = parsed.netloc.replace("www.", "")
                    if not domain:
                        continue
                    dom_id = f"domain:{domain}"
                    if dom_id not in added_nodes:
                        nodes.append(
                            {
                                "id": dom_id,
                                "label": domain,
                                "title": f"Source: {domain}",
                                "group": "source",
                                "val": 2.0,
                            }
                        )
                        added_nodes.add(dom_id)

                    edge_key = (c_id, dom_id)
                    if edge_key not in edge_pairs:
                        edges.append({"from": c_id, "to": dom_id})
                        edge_pairs.add(edge_key)
                except Exception:
                    continue

    return {"nodes": nodes, "edges": edges}
