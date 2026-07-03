"""Uploads state — composer file attachments and their processing lifecycle.

Populated in section 7: mirrors the design-system `upload` machine
(uploading → processing → ready / error), associates ready files with the chat,
and gates research until attachments finish ingesting.
"""

from __future__ import annotations

import reflex as rx


class UploadsState(rx.State):
    """Attachment lifecycle. Wired to the ingestion pipeline in 7.2."""
