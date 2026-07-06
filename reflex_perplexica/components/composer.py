"""The search composer — query input + Speed/Balanced/Quality mode selector.

Used centered in the home empty-state hero and (later) as the sticky bottom bar of
an active conversation. Built from the wrapped Carbon primitives so it inherits the
active theme automatically.
"""

from __future__ import annotations

import reflex as rx

from reflex_perplexica import design_system as ds
from reflex_perplexica.states.search import MODES, SearchState
from reflex_perplexica.states.uploads import UploadsState


def _mode_button(mode: dict[str, str]) -> rx.Component:
    active = SearchState.mode == mode["id"]
    return rx.box(
        rx.text(mode["label"], class_name="text-xs font-medium leading-none"),
        rx.text(mode["eta"], class_name="text-[10px] leading-none mt-0.5 opacity-70"),
        on_click=SearchState.set_mode(mode["id"]),
        title=mode["hint"],
        role="radio",
        aria_checked=rx.cond(active, "true", "false"),
        class_name="flex flex-col items-center px-3 py-1.5 rounded-lg cursor-pointer "
        "transition-colors duration-150 select-none",
        background=rx.cond(active, "var(--surface-primary)", "transparent"),
        color=rx.cond(active, "var(--text-accent)", "var(--text-muted)"),
        box_shadow=rx.cond(active, "0 1px 2px rgba(0,0,0,0.08)", "none"),
    )


def _mode_selector() -> rx.Component:
    return rx.box(
        *[_mode_button(m) for m in MODES],
        role="radiogroup",
        aria_label="Optimization mode",
        class_name="flex items-center gap-1 p-1 rounded-xl",
        background="var(--surface-hover)",
    )


def composer(
    placeholder: str = "Ask anything…",
    on_submit: rx.EventHandler | None = None,
    show_uploader: bool = False,
    chat_id: rx.Var[str] | str = "",
    streaming: rx.Var[bool] | bool = False,
    on_stop: rx.EventHandler | None = None,
) -> rx.Component:
    """Renders the query input composer, optionally incorporating the FileUploader.

    On the active conversation, `streaming`/`on_stop` turn the send control into an
    animated Send↔Stop morph: while a turn streams, the button stops it (D5).
    """
    submit_action = on_submit if on_submit is not None else SearchState.submit

    # While streaming the send control acts as Stop; otherwise it submits.
    send_click = (
        rx.cond(streaming, on_stop, submit_action) if on_stop is not None else submit_action
    )

    # Disable button if uploads are in progress (but never while streaming — Stop
    # must stay clickable).
    is_busy = UploadsState.state == "busy"

    return rx.box(
        rx.cond(
            show_uploader & (chat_id != ""),
            rx.box(
                ds.file_uploader(
                    files=UploadsState.files,
                    accept=".pdf,.docx,.txt",
                    disabled=False,
                    state=UploadsState.state,
                    chat_id=chat_id,
                    on_select=UploadsState.select_files,
                    on_remove=UploadsState.remove_file,
                ),
                class_name="mb-3",
            ),
        ),
        # debounce_input keeps typing client-side and syncs state at the debounce
        # boundary — a bare controlled input drops keystrokes whenever the
        # websocket round-trip is slower than the typing cadence.
        rx.debounce_input(
            ds.composer_input(
                id="composer-input",
                aria_label="Search query",
                placeholder=placeholder,
                value=SearchState.query,
                on_change=SearchState.set_query,
                on_submit=submit_action,
                min_rows=1,
                max_rows=8,
            ),
            debounce_timeout=100,
        ),
        rx.box(
            _mode_selector(),
            ds.button(
                ds.icon_swap(
                    rx.icon("arrow-up", size=18),
                    rx.icon("square", size=18, fill="currentColor"),
                    active=streaming,
                ),
                variant="primary",
                size="md",
                on_click=send_click,
                disabled=rx.cond(streaming, False, is_busy),
                aria_label=rx.cond(streaming, "Stop generating", "Send query"),
            ),
            class_name="flex items-center justify-between gap-3 mt-3",
        ),
        class_name="fyoa-card-shadow w-full max-w-2xl rounded-2xl p-3",
        border="1px solid var(--border-default)",
        background="var(--surface-whisper)",
    )
