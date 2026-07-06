"""Shared — read-only public view of a shared answer (/s/{slug}) (task 8.3)."""

from __future__ import annotations

from typing import Any

import reflex as rx

from reflex_perplexica.components.blocks import blocks_list
from reflex_perplexica.components.sources import sources_panel
from reflex_perplexica.db.repos import shares as shares_repo


class SharedState(rx.State):
    """Manages the shared message lookup and loading states."""

    share_slug: str = ""  # distinct from the [slug] route arg (shadowing is an error)
    # Dict-shaped: Message.blocks is a discriminated union Reflex cannot type.
    message: dict[str, Any] | None = None
    error: str = ""

    @rx.event
    async def on_load(self):
        """Resolves the share link slug on mount to fetch the shared turn."""
        slug = self.router.page.params.get("slug")
        if not slug:
            return

        self.share_slug = slug
        self.message = None
        self.error = ""

        try:
            msg = await shares_repo.get_share(slug)
            if msg:
                self.message = msg.model_dump()
            else:
                self.error = "This shared answer isn't available yet."
        except Exception as e:
            self.error = f"Error loading shared answer: {e}"


def shared() -> rx.Component:
    """The read-only shared turn page wrapper, loaded on_load."""
    return rx.box(
        # Simple non-app shell header
        rx.box(
            rx.link(
                "FYOA",
                href="/",
                class_name="text-xl font-semibold tracking-tight no-underline",
                color="var(--text-primary)",
            ),
            rx.text("Shared answer", class_name="text-xs", color="var(--text-muted)"),
            class_name="flex items-center justify-between px-4 md:px-8 py-4",
            border_bottom="1px solid var(--border-default)",
        ),
        # Shared content
        rx.cond(
            SharedState.message,
            rx.box(
                rx.heading(
                    SharedState.message["query"],
                    size="6",
                    class_name="font-semibold text-[var(--text-primary)] mb-6",
                ),
                rx.box(
                    rx.box(
                        blocks_list(
                            SharedState.message["blocks"], SharedState.message["source_indices"]
                        ),
                        class_name="flex-1 min-w-0",
                    ),
                    sources_panel(SharedState.message["sources"]),
                    class_name="flex flex-col lg:flex-row gap-6 w-full",
                ),
                class_name="w-full max-w-5xl mx-auto px-4 md:px-8 py-10",
            ),
            # Error / Loading fallback
            rx.box(
                rx.text(
                    SharedState.share_slug,
                    class_name="fyoa-mono text-xs mb-4",
                    color="var(--text-muted)",
                ),
                rx.text(
                    SharedState.error,
                    class_name="text-sm",
                    color="var(--text-secondary)",
                ),
                class_name="w-full max-w-3xl mx-auto px-4 md:px-8 py-16",
            ),
        ),
        on_mount=SharedState.on_load,
        class_name=rx.color_mode_cond(
            light="fyoa-shell cds--g10 min-h-dvh",
            dark="fyoa-shell cds--g100 min-h-dvh",
        ),
    )
