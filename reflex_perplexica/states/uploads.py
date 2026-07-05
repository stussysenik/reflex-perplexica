"""Uploads state — composer file attachments and their processing lifecycle."""

from __future__ import annotations

import asyncio
from typing import Any

import reflex as rx

from reflex_perplexica.db.client import get_db
from reflex_perplexica.db.repos import uploads as uploads_repo
from reflex_perplexica.db.repos._common import rows


class UploadsState(rx.State):
    """Attachment lifecycle. Wired to the ingestion pipeline in 7.2."""

    active_chat_id: str = ""  # distinct from the [chat_id] route arg (shadowing is an error)
    files: list[dict[str, Any]] = []  # noqa: RUF012
    state: str = "idle"  # idle | busy

    def _update_busy_state(self) -> None:
        # busy if any file is in a non-terminal state
        if any(f.get("status") in ("uploading", "processing") for f in self.files):
            self.state = "busy"
        else:
            self.state = "idle"

    async def _load_uploads(self, chat_id: str) -> None:
        """Helper to load uploads list without rx.event wrapping."""
        self.active_chat_id = chat_id
        db_uploads = await uploads_repo.list_uploads(chat_id)
        self.files = [
            {"name": u.filename, "status": u.status.value, "error": u.error} for u in db_uploads
        ]
        self._update_busy_state()

    @rx.event
    async def load_uploads(self, chat_id: str) -> Any | None:
        """Load uploaded files list for the active conversation and start polling if needed."""
        await self._load_uploads(chat_id)
        if self.state == "busy":
            return UploadsState.poll_uploads
        return None

    @rx.event
    def select_files(self, names: list[str]) -> Any | None:
        """Adds file placeholders immediately and spawns status polling."""
        for name in names:
            if not any(f.get("name") == name for f in self.files):
                self.files.append({"name": name, "status": "uploading"})
        self.state = "busy"
        return UploadsState.poll_uploads

    @rx.event(background=True)  # type: ignore[operator]  # EventNamespace stubs lag the runtime API
    async def poll_uploads(self):
        """Periodically queries SurrealDB to update progress chips until ingestion terminates."""
        while True:
            async with self:
                if not self.active_chat_id:
                    break
                db_uploads = await uploads_repo.list_uploads(self.active_chat_id)
                self.files = [
                    {"name": u.filename, "status": u.status.value, "error": u.error}
                    for u in db_uploads
                ]
                self._update_busy_state()
                if self.state == "idle":
                    break
            await asyncio.sleep(0.5)

    @rx.event
    async def remove_file(self, name: str) -> None:
        """Purge file record and vector-indexed chunks from SurrealDB."""
        if not self.active_chat_id:
            return

        db = await get_db()
        from surrealdb import RecordID

        # Query upload IDs matching this name and chat
        result = await db.query(
            "SELECT id FROM upload WHERE chat = $c AND filename = $f",
            {"c": RecordID("chat", self.active_chat_id), "f": name},
        )
        for row in rows(result):
            upload_id = row.get("id")
            if upload_id:
                # Delete chunks and the upload record itself
                await db.query("DELETE upload_chunk WHERE upload = $u;DELETE $u;", {"u": upload_id})

        # Reload the uploads list
        await self._load_uploads(self.active_chat_id)
