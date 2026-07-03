"""Discover — topic prompt launcher (news feed stays flag-off, as in the reference).

Each category is a Carbon tile holding clickable prompts that deep-link into a
search (`/?q=…`). This mirrors the reference's Research / Analysis / Discovery cards.
"""

from __future__ import annotations

from urllib.parse import quote

import reflex as rx

from reflex_perplexica import design_system as ds
from reflex_perplexica.components.shell import app_shell

_CATEGORIES: list[dict[str, object]] = [
    {
        "title": "Research",
        "icon": "flask-conical",
        "prompts": [
            "Summarize the latest advances in solid-state batteries",
            "What does recent research say about intermittent fasting?",
            "Compare leading approaches to carbon capture",
        ],
    },
    {
        "title": "Analysis",
        "icon": "chart-line",
        "prompts": [
            "Break down the causes of the 2008 financial crisis",
            "Analyze the trade-offs between REST and GraphQL",
            "What are the geopolitical implications of rare-earth supply chains?",
        ],
    },
    {
        "title": "Discovery",
        "icon": "compass",
        "prompts": [
            "Explain quantum entanglement like I'm 19",
            "What are the most promising fusion energy startups?",
            "Tell me about lesser-known ancient engineering marvels",
        ],
    },
]


def _prompt(text: str) -> rx.Component:
    return rx.link(
        rx.text(text, class_name="text-sm leading-snug"),
        href=f"/?q={quote(str(text))}",
        class_name="fyoa-navitem block px-3 py-2.5 rounded-lg no-underline",
        color="var(--text-secondary)",
        text_decoration="none",
        _hover={"color": "var(--text-accent)"},
    )


def _category(cat: dict[str, object]) -> rx.Component:
    return ds.tile(
        rx.box(
            rx.icon(str(cat["icon"]), size=20, color="var(--text-accent)"),
            rx.heading(str(cat["title"]), size="4", class_name="font-semibold"),
            class_name="flex items-center gap-2 mb-3",
        ),
        rx.box(
            *[_prompt(str(p)) for p in cat["prompts"]],  # type: ignore[union-attr]
            class_name="space-y-0.5",
        ),
        density="comfortable",
    )


def discover() -> rx.Component:
    return app_shell(
        rx.box(
            rx.heading("Discover", size="7", class_name="font-semibold tracking-tight mb-1"),
            rx.text(
                "Jumping-off points for research, analysis, and open-ended exploration.",
                class_name="text-sm mb-6",
                color="var(--text-secondary)",
            ),
            rx.box(
                *[_category(c) for c in _CATEGORIES],
                class_name="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4",
            ),
            class_name="w-full max-w-5xl mx-auto px-4 md:px-8 py-8",
        )
    )
