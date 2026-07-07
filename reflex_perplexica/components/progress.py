"""Progress timeline component: renders live research progress steps."""

from __future__ import annotations

import reflex as rx

from reflex_perplexica import design_system as ds
from reflex_perplexica.states.chat import ChatState


def progress_timeline() -> rx.Component:
    """Renders the ProgressTimeline if the session is currently streaming research."""
    return rx.cond(
        ChatState.streaming,
        rx.box(
            rx.heading("Research Progress", size="3", class_name="font-semibold mb-2"),
            # Before the first substep arrives, ProgressTimeline renders a skeleton
            # + this phase label so the surface is never blank (D-progress).
            ds.progress_timeline(
                steps=ChatState.progress_steps,
                eta_label=ChatState.progress_eta,
                phase_label=ChatState.current_step_label,
                state=ChatState.progress_state,
            ),
            class_name="fyoa-tabular w-full p-4 rounded-xl border border-[var(--border-default)] bg-[var(--surface-whisper)] my-4",
        ),
        rx.fragment(),
    )
