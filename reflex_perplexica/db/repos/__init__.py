"""Repositories — the SurrealQL surface. Callers import these modules by name.

from reflex_perplexica.db.repos import chats, uploads, shares, modes
"""

from __future__ import annotations

from reflex_perplexica.db.repos import chats, modes, shares, uploads

__all__ = ["chats", "modes", "shares", "uploads"]
