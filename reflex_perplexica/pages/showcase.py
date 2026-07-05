"""Design-system showcase — smoke-render each parity component (task 5.3).

A dev-only gallery that instantiates every new `design_system` binding with sample
props so we can confirm each React component compiles and mounts through Reflex.
Not linked in primary navigation; reachable at `/showcase`.
"""

from __future__ import annotations

import reflex as rx

from reflex_perplexica import design_system as ds
from reflex_perplexica.components.shell import app_shell


def _section(title: str, *children: rx.Component) -> rx.Component:
    return rx.box(
        rx.heading(title, size="4", class_name="font-semibold mb-3"),
        rx.box(*children, class_name="space-y-3"),
        class_name="mb-8",
    )


def showcase() -> rx.Component:
    return app_shell(
        rx.box(
            rx.heading("Design system", size="7", class_name="font-semibold tracking-tight mb-6"),
            _section(
                "CitedText",
                ds.cited_text(
                    text="Solid-state batteries reach higher density [1] and are safer [2].",
                    valid_indices=[1, 2],
                    size="md",
                ),
            ),
            _section(
                "CitedText (streaming reveal)",
                ds.cited_text(
                    text="This answer reveals word by word [1] while the stream is live [2].",
                    valid_indices=[1, 2],
                    size="md",
                    streaming=True,
                ),
            ),
            _section(
                "IconSwap (send ↔ stop)",
                ds.icon_swap(
                    rx.icon("arrow-up", size=18),
                    rx.icon("square", size=18),
                    active=False,
                ),
            ),
            _section(
                "ComposerInput",
                ds.composer_input(
                    value="",
                    placeholder="Ask a follow-up… (Enter sends, Shift+Enter for a new line)",
                    aria_label="Sample composer",
                    min_rows=1,
                    max_rows=8,
                ),
            ),
            _section(
                "StickToBottom",
                rx.box(
                    ds.stick_to_bottom(
                        rx.vstack(
                            *[
                                rx.box(
                                    f"Scrollable line {i + 1}",
                                    class_name="py-2 text-sm",
                                    color="var(--text-secondary)",
                                )
                                for i in range(24)
                            ],
                            class_name="p-3",
                        ),
                        streaming=True,
                    ),
                    class_name="h-56 rounded-lg overflow-hidden",
                    border="1px solid var(--border-default)",
                ),
            ),
            _section(
                "SourceCard",
                ds.source_card(
                    index=1,
                    title="Advances in solid-state electrolytes",
                    url="https://example.com/solid-state",
                    snippet="A 2025 review of sulfide and oxide electrolyte progress.",
                    state="default",
                ),
            ),
            _section(
                "ProgressTimeline",
                ds.progress_timeline(
                    steps=[
                        {"stage": "plan", "label": "Planning research", "elapsedMs": 320},
                        {"stage": "gather", "label": "Searching the web", "elapsedMs": 1840},
                        {"stage": "draft", "label": "Drafting answer", "elapsedMs": 2610},
                    ],
                    eta_label="~4s remaining",
                    state="running",
                ),
            ),
            _section(
                "ActionBar",
                ds.action_bar(bookmarked=False, tts_state="idle", layout="row"),
            ),
            _section(
                "SuggestionChips",
                ds.suggestion_chips(
                    questions=[
                        "How do oxide electrolytes compare?",
                        "What limits fast charging?",
                    ],
                    size="md",
                ),
            ),
            _section(
                "WidgetCard",
                ds.widget_card(
                    kind="weather",
                    title="Berlin",
                    data={
                        "unit": "°C",
                        "days": [
                            {"date": "Mon", "high": 22, "low": 13},
                            {"date": "Tue", "high": 24, "low": 14},
                        ],
                    },
                ),
            ),
            _section(
                "FileUploader",
                ds.file_uploader(
                    files=[
                        {"name": "paper.pdf", "status": "ready"},
                        {"name": "notes.txt", "status": "busy"},
                    ],
                    accept=".pdf,.docx,.txt",
                    disabled=False,
                    state="idle",
                ),
            ),
            _section(
                "ModeSelector",
                ds.mode_selector(
                    modes=[
                        {"id": "speed", "label": "Speed", "eta": "~5s"},
                        {"id": "balanced", "label": "Balanced", "eta": "~15s"},
                        {"id": "quality", "label": "Quality", "eta": "~40s"},
                    ],
                    selected="balanced",
                    size="md",
                ),
            ),
            class_name="w-full max-w-3xl mx-auto px-4 md:px-8 py-8",
        )
    )
