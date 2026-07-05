"""Persisted record entities. Repositories map SurrealDB rows to/from these.

`id` fields hold the bare record key (the part after `table:`), which is what the
`/c/{chat_id}` and `/s/{slug}` routes use; repositories handle the `table:key`
conversion so SurrealQL never leaks past `db/repos/`.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from enum import Enum

from pydantic import BaseModel, Field, computed_field

from reflex_perplexica.models.blocks import Block, SourceBlock

# Trashed chats are hard-deleted this many days after `trashed_at`.
TRASH_RETENTION_DAYS = 30


def trash_days_remaining(trashed_at: datetime | None, *, now: datetime | None = None) -> int:
    """Whole days until an expired-trash purge; 0 once due. None if not trashed."""
    if trashed_at is None:
        return TRASH_RETENTION_DAYS
    ref = now or datetime.now(UTC)
    if trashed_at.tzinfo is None:
        trashed_at = trashed_at.replace(tzinfo=UTC)
    due = trashed_at + timedelta(days=TRASH_RETENTION_DAYS)
    remaining = (due - ref).total_seconds()
    return max(0, int(remaining // 86400) + (1 if remaining % 86400 else 0))


class Role(str, Enum):
    user = "user"
    assistant = "assistant"


class Message(BaseModel):
    id: str = ""
    role: Role
    query: str = ""  # populated for user turns
    blocks: list[Block] = Field(default_factory=list)  # populated for assistant turns
    sources: list[SourceBlock] = Field(default_factory=list)
    created_at: datetime | None = None

    @computed_field  # type: ignore[prop-decorator]  # serialized for the client: copy/TTS read it off the turn
    @property
    def text_content(self) -> str:
        return "".join(b.content for b in self.blocks if b.type == "text")

    @computed_field  # type: ignore[prop-decorator]  # serialized: which [n] markers are clickable
    @property
    def source_indices(self) -> list[int]:
        return [s.index for s in self.sources]


class Chat(BaseModel):
    id: str = ""
    title: str = ""
    mode: str = "balanced"
    messages: list[Message] = Field(default_factory=list)
    upload_ids: list[str] = Field(default_factory=list)
    created_at: datetime | None = None
    updated_at: datetime | None = None
    # Library lifecycle — nullable timestamps, one per transition.
    bookmarked_at: datetime | None = None
    archived_at: datetime | None = None
    trashed_at: datetime | None = None


class UploadStatus(str, Enum):
    uploading = "uploading"
    processing = "processing"
    ready = "ready"
    error = "error"


class Upload(BaseModel):
    id: str = ""
    chat_id: str
    filename: str
    mime: str
    status: UploadStatus = UploadStatus.uploading
    chunk_count: int = 0
    error: str = ""
    created_at: datetime | None = None


class UploadChunk(BaseModel):
    id: str = ""
    upload_id: str
    chat_id: str
    ordinal: int
    content: str
    embedding: list[float] = Field(default_factory=list)  # embedding_dim floats


class SharedLink(BaseModel):
    slug: str = ""
    chat_id: str
    message_id: str
    created_at: datetime | None = None


class ModeConfig(BaseModel):
    """Per-mode research budget — hard iteration cap + soft ms time budget."""

    mode: str  # speed | balanced | quality
    max_iterations: int = Field(..., ge=1)
    time_budget_ms: int = Field(..., ge=0)


# Reference-matching defaults, also seeded by db/schema.surql. Used for
# reset-to-default in Settings and as the fallback when the DB has no row yet.
DEFAULT_MODE_CONFIGS: dict[str, ModeConfig] = {
    "speed": ModeConfig(mode="speed", max_iterations=2, time_budget_ms=7000),
    "balanced": ModeConfig(mode="balanced", max_iterations=6, time_budget_ms=16000),
    "quality": ModeConfig(mode="quality", max_iterations=25, time_budget_ms=35000),
}
