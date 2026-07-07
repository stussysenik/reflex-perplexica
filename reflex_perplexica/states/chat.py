"""Chat-surface state for `/c/{chat_id}`.

Manages the active research session, streaming events from the Temporal workflow,
and chat-level actions (bookmarks, shares, exports, TTS).
"""

from __future__ import annotations

import asyncio
from typing import Any

import reflex as rx

from reflex_perplexica.db.repos import chats as chats_repo
from reflex_perplexica.db.repos import modes as modes_repo
from reflex_perplexica.db.repos import shares as shares_repo
from reflex_perplexica.db.repos import uploads as uploads_repo
from reflex_perplexica.models.blocks import EventKind, SourceBlock, WidgetBlock
from reflex_perplexica.models.record import (
    DEFAULT_MODE_CONFIGS,
    Chat,
    Message,
    ModeConfig,
    Role,
)
from reflex_perplexica.states.uploads import UploadsState


def turn_workflow_id(chat_id: str, user_message_id: str, attempt: int) -> str:
    """Per-turn, per-attempt Temporal workflow ID.

    Distinct triggering user messages get distinct IDs, so a follow-up starts a
    fresh workflow instead of re-reading the previous (completed) one; regeneration
    keeps the message ID and bumps only the ``a{attempt}`` suffix. A mid-turn page
    refresh recomputes the same ID and reattaches to the running workflow.
    """
    return f"research-{chat_id}-{user_message_id}-a{attempt}"


class ChatState(rx.State):
    """The research session state. Handles workflow query polling and turn actions."""

    active_chat_id: str = ""  # distinct from the [chat_id] route arg (shadowing is an error)
    # Dict-shaped at the state boundary: Reflex can't type the Block discriminated
    # union, so Message/Block models are model_dump()ed here and typed models stay
    # in the brain/workflow layer. `_chat` is a backing var (never serialized).
    messages: list[dict[str, Any]] = []  # noqa: RUF012
    _chat: Chat | None = None

    # Active Turn Streaming state
    streaming: bool = False
    attempt: int = 0  # regeneration counter for the current turn's workflow ID
    _active_workflow_id: str = ""  # backing var: the turn's Temporal handle, for Stop
    active_blocks: list[dict[str, Any]] = []  # noqa: RUF012
    active_sources: list[dict[str, Any]] = []  # noqa: RUF012
    active_suggestions: list[str] = []  # noqa: RUF012
    active_widgets: list[dict[str, Any]] = []  # noqa: RUF012

    # Progress timeline state
    progress_steps: list[dict[str, Any]] = []  # noqa: RUF012
    progress_state: str = "done"  # running | done | error
    current_step_label: str = ""
    progress_eta: str = ""
    active_error: str = ""

    # Interaction states
    highlighted_source_index: int = 0
    tts_state: str = "idle"  # idle | playing | paused
    tts_message_id: str = ""

    @rx.var
    def bookmarked(self) -> bool:
        if not self._chat:
            return False
        return self._chat.bookmarked_at is not None

    @rx.var
    def active_text(self) -> str:
        """Joined text of the streaming turn — copy/TTS during streaming."""
        return "".join(b.get("content", "") for b in self.active_blocks if b.get("type") == "text")

    @rx.var
    def active_source_indices(self) -> list[int]:
        return [s["index"] for s in self.active_sources]

    @rx.var
    def active_query(self) -> str:
        """The in-flight turn's user query — the last message is the user's during a turn."""
        if not self.messages:
            return ""
        return self.messages[-1].get("query", "")

    @rx.var
    def active_message_id(self) -> str:
        """The in-flight turn's triggering user-message id, scoping the live action bar."""
        if not self.messages:
            return ""
        return self.messages[-1].get("id", "")

    def _start_active_turn(self) -> None:
        """Optimistically open the active-turn surface with a running skeleton.

        Clears the previous turn's ``active_*`` state and flips ``streaming`` on with
        ``progress_state='running'`` so ProgressTimeline shows its skeleton on the
        same render as the user bubble, before ``poll_workflow`` connects to Temporal.
        """
        self.active_blocks = []
        self.active_sources = []
        self.active_suggestions = []
        self.active_widgets = []
        self.progress_steps = []
        self.progress_eta = ""
        self.active_error = ""
        self.current_step_label = "Starting research…"
        self.progress_state = "running"
        self.streaming = True

    @rx.event
    async def on_load(self) -> Any | None:
        """Page mount entrypoint: load chat history and run research loop if query is fresh."""
        chat_id = self.router.page.params.get("chat_id")
        if not chat_id:
            return None

        self.active_chat_id = chat_id
        # Reset state fields
        self.active_blocks = []
        self.active_sources = []
        self.active_suggestions = []
        self.active_widgets = []
        self.progress_steps = []
        self.progress_state = "done"
        self.current_step_label = ""
        self.progress_eta = ""
        self.active_error = ""
        self.streaming = False
        self.attempt = 0

        chat = await chats_repo.get_chat(chat_id)
        if not chat:
            self.active_error = f"Chat {chat_id} not found."
            self.progress_state = "error"
            return None

        self._chat = chat
        self.messages = [m.model_dump() for m in chat.messages]

        # Synchronize UploadsState files list
        uploads_state = await self.get_state(UploadsState)
        await uploads_state._load_uploads(chat_id)

        # If last turn is from User and there is no Assistant reply yet, start
        # research — but never for an ungated visitor (require_gate will redirect
        # them; this stops a direct /c/<id> hit from burning LLM tokens first).
        if chat.messages and chat.messages[-1].role == Role.user:
            from reflex_perplexica.states.auth import AuthState

            auth = await self.get_state(AuthState)
            if not auth.verified:
                return None
            # Immediate, never-blank feedback for a fresh query (same as follow-ups).
            self._start_active_turn()
            return ChatState.poll_workflow
        return None

    @rx.event(background=True)  # type: ignore[operator]  # EventNamespace stubs lag the runtime API
    async def poll_workflow(self):
        """Poll the Temporal research workflow query loop and stream blocks."""
        from reflex_perplexica.workflows.research import ResearchInput, ResearchWorkflow
        from reflex_perplexica.workflows.worker import connect

        # Connect to temporal
        try:
            client = await connect()
        except Exception as e:
            async with self:
                self.active_error = f"Failed to connect to Temporal: {e}"
                self.progress_state = "error"
                self.streaming = False
            return

        chat_id = self.active_chat_id
        run_wf = False
        mode_config: ModeConfig | None = None  # known only when we start the workflow

        # The last user message + attempt counter identify this turn's workflow.
        # Fetched up front so the ID is per-turn (follow-ups start fresh; refresh
        # mid-turn reattaches) rather than the old collision-prone research-{chat_id}.
        chat = await chats_repo.get_chat(chat_id)
        if not chat or not chat.messages:
            async with self:
                self.active_error = "Conversation not found or query missing."
                self.progress_state = "error"
                self.streaming = False
            return

        last_msg = next((m for m in reversed(chat.messages) if m.role == Role.user), None)
        if not last_msg:
            async with self:
                self.active_error = "No user query found."
                self.progress_state = "error"
                self.streaming = False
            return

        workflow_id = turn_workflow_id(chat_id, last_msg.id, self.attempt)
        async with self:
            self._active_workflow_id = workflow_id

        # Verify if workflow is already registered
        try:
            handle = client.get_workflow_handle(workflow_id)
            await handle.query(ResearchWorkflow.is_done)
        except Exception:
            run_wf = True

        if run_wf:
            async with self:
                self.progress_state = "running"
                self.streaming = True
                self.active_error = ""
                self.active_blocks = []
                self.active_sources = []
                self.active_suggestions = []
                self.active_widgets = []
                self.progress_steps = []

            # Resolve mode budget config
            try:
                mode_config = await modes_repo.get_mode(chat.mode)
            except Exception:
                mode_config = DEFAULT_MODE_CONFIGS[chat.mode]

            # Ingestion / attachments check
            has_uploads = await uploads_repo.has_ready_uploads(chat_id)

            # Build history string
            context_turns = []
            for m in chat.messages[:-1]:
                if m.role == Role.user:
                    context_turns.append(f"User: {m.query}")
                else:
                    text_content = next((b.content for b in m.blocks if b.type == "text"), "")
                    context_turns.append(f"Assistant: {text_content}")
            chat_context = "\n".join(context_turns)

            # Execute the Research workflow
            try:
                handle = await client.start_workflow(
                    ResearchWorkflow.run,
                    ResearchInput(
                        chat_id=chat_id,
                        query=last_msg.query,
                        mode=chat.mode,
                        mode_config=mode_config,
                        has_uploads=has_uploads,
                        chat_context=chat_context,
                    ),
                    id=workflow_id,
                    task_queue="research",
                )
            except Exception as e:
                async with self:
                    self.active_error = f"Failed to start research workflow: {e}"
                    self.progress_state = "error"
                    self.streaming = False
                return

        # Poll queries
        while True:
            try:
                events = await handle.query(ResearchWorkflow.stream)
                is_done = await handle.query(ResearchWorkflow.is_done)
            except Exception:
                is_done = True
                events = []

            if events:
                async with self:
                    new_blocks: list[dict[str, Any]] = []
                    new_sources: list[dict[str, Any]] = []
                    new_suggestions: list[str] = []
                    new_widgets: list[dict[str, Any]] = []
                    new_progress: list[dict[str, Any]] = []

                    for event in events:
                        if event.kind == EventKind.progress:
                            new_progress.append(
                                {
                                    "stage": event.stage.value,
                                    "label": event.step,
                                    "elapsedMs": event.elapsed_ms,
                                }
                            )
                            self.current_step_label = event.step
                        elif event.kind == EventKind.block:
                            block = event.block
                            if block is not None:
                                btype = getattr(block, "type", "")
                                if btype == "text":
                                    new_blocks.append(block.model_dump())
                                elif btype == "source" and isinstance(block, SourceBlock):
                                    new_sources.append(block.model_dump())
                                elif btype == "widget" and isinstance(block, WidgetBlock):
                                    new_widgets.append(block.model_dump())
                                elif btype == "suggestion" and hasattr(block, "questions"):
                                    new_suggestions = getattr(block, "questions", [])
                        elif event.kind == EventKind.completed:
                            self.progress_state = "done"
                            self.streaming = False
                        elif event.kind == EventKind.failed:
                            self.progress_state = "error"
                            self.active_error = event.error or "Research synthesis failed."
                            self.streaming = False

                    self.active_blocks = new_blocks
                    self.active_sources = new_sources
                    self.active_suggestions = new_suggestions
                    self.active_widgets = new_widgets
                    self.progress_steps = new_progress

                    # Compute live ETA
                    if self.streaming and mode_config is not None:
                        elapsed = events[-1].elapsed_ms
                        budget = mode_config.time_budget_ms
                        rem = max(0, int((budget - elapsed) / 1000))
                        self.progress_eta = f"~{rem}s remaining" if rem > 0 else "Finishing up..."

            if is_done or not self.streaming:
                break
            await asyncio.sleep(0.25)

        # Refresh state messages on completion
        chat = await chats_repo.get_chat(chat_id)
        if chat:
            async with self:
                self._chat = chat
                self.messages = [m.model_dump() for m in chat.messages]
                self.progress_state = "done"
                self.streaming = False

    @rx.event
    async def submit_follow_up(self, query: str) -> Any | None:
        """Submit a new search turn to the existing conversation thread."""
        query_text = query.strip()
        if not query_text or self.streaming:
            return None

        # New turn → fresh attempt counter (the new message ID already makes the
        # workflow ID distinct; this keeps the suffix at a0 for the first run).
        self.attempt = 0

        # Add user query message
        await chats_repo.add_message(self.active_chat_id, Message(role=Role.user, query=query_text))
        chat = await chats_repo.get_chat(self.active_chat_id)
        if chat:
            self._chat = chat
            self.messages = [m.model_dump() for m in chat.messages]

        # Optimistically open the active-turn surface on the same render as the
        # user bubble — a running skeleton shows before Temporal connects, so the
        # answer area is never blank. poll_workflow then fills the live substeps.
        self._start_active_turn()

        # Trigger Temporal loop for follow-up turn by returning EventSpec
        return ChatState.poll_workflow

    @rx.event
    async def stop_generation(self) -> None:
        """Signal the running research workflow to stop, keeping partial output.

        Optimistically flips ``streaming`` off (gating further sends and breaking
        the poll loop); the workflow finishes early through its normal completion
        path and persists whatever it has.
        """
        if not self.streaming or not self._active_workflow_id:
            return
        from reflex_perplexica.workflows.research import ResearchWorkflow
        from reflex_perplexica.workflows.worker import connect

        self.current_step_label = "Stopping…"
        try:
            client = await connect()
            handle = client.get_workflow_handle(self._active_workflow_id)
            await handle.signal(ResearchWorkflow.stop)
        except Exception:
            pass  # optimistic: UI already reflects the stop; workflow completes on its own
        self.streaming = False

    @rx.event
    async def regenerate(self) -> Any | None:
        """Discard the last assistant turn and re-run research as a new attempt."""
        if self.streaming:
            return None
        await chats_repo.remove_last_assistant_message(self.active_chat_id)
        self.attempt += 1
        chat = await chats_repo.get_chat(self.active_chat_id)
        if chat:
            self._chat = chat
            self.messages = [m.model_dump() for m in chat.messages]
        return ChatState.poll_workflow

    @rx.event
    def handle_cite_click(self, index: int) -> Any:
        """Highlight and scroll the target citation card in the sources pane."""
        self.highlighted_source_index = index
        return rx.scroll_to(f"source-{index}")

    @rx.event
    async def handle_bookmark(self) -> None:
        """Toggle bookmark state of the entire chat."""
        if not self.active_chat_id:
            return
        new_state = not self.bookmarked
        await chats_repo.bookmark(self.active_chat_id, new_state)
        # Reload chat to update updated_at / bookmarked_at
        self._chat = await chats_repo.get_chat(self.active_chat_id)

    @rx.event
    async def handle_share(self, message_id: str) -> list[Any]:
        """Share the specific turn; generate slug, copy to clipboard, and toast."""
        slug = await shares_repo.create_share(self.active_chat_id, message_id)
        share_url = f"{self.router.page.host}/s/{slug}"
        return [
            rx.set_clipboard(share_url),
            rx.toast(f"Share link copied to clipboard: {share_url}"),
        ]

    @rx.event
    def handle_copy(
        self, kind: str, query: str, content: str, sources: list[dict[str, Any]]
    ) -> list[Any]:
        """Copy text according to requested copy kind (formatted | plain | with-sources)."""
        if kind == "plain" or kind == "formatted":
            text = content
        elif kind == "with-sources":
            srcs_list = []
            for s in sources:
                srcs_list.append(f"[{s.get('index')}] {s.get('title')} ({s.get('url')})")
            text = f"{content}\n\nSources:\n" + "\n".join(srcs_list)
        else:
            text = content
        return [rx.set_clipboard(text), rx.toast("Answer copied to clipboard")]

    @rx.event
    def handle_export_markdown(
        self, query: str, content: str, sources: list[dict[str, Any]]
    ) -> Any:
        """Export answer as Markdown and trigger download."""
        srcs_list = []
        for s in sources:
            srcs_list.append(f"[{s.get('index')}] [{s.get('title')}]({s.get('url')})")
        markdown_str = f"# Query: {query}\n\n## Answer\n{content}\n\n### Sources\n" + "\n".join(
            srcs_list
        )
        return rx.download(data=markdown_str, filename=f"answer-{self.active_chat_id}.md")

    @rx.event
    def handle_export_pdf(self, query: str, content: str, sources: list[dict[str, Any]]) -> Any:
        """Export the answer turn as a real PDF (query, answer, numbered sources)."""
        from reflex_perplexica.export import answer_pdf

        return rx.download(
            data=answer_pdf(query, content, sources), filename=f"answer-{self.active_chat_id}.pdf"
        )

    @rx.event
    def handle_tts(self, message_id: str, text: str) -> Any:
        """Speak answer text client-side via Web Speech Synthesis, toggling play state."""
        if self.tts_state == "playing" and self.tts_message_id == message_id:
            self.tts_state = "idle"
            self.tts_message_id = ""
            return rx.call_script("window.speechSynthesis.cancel();")

        self.tts_state = "playing"
        self.tts_message_id = message_id

        # Clean inline citation brackets from audio read-out
        clean_text = text.replace("[", " ").replace("]", " ")
        # Escape quotes for safety in browser call_script context
        clean_text = clean_text.replace("'", "\\'").replace('"', '\\"')

        # Trigger SpeechSynthesis utterance and update state back to idle on end
        return rx.call_script(
            f"window.speechSynthesis.cancel(); "
            f"var u = new SpeechSynthesisUtterance('{clean_text}'); "
            f"u.onend = () => {{ window.Reflex.states.chat_state.set_tts_state('idle'); }}; "
            f"window.speechSynthesis.speak(u);"
        )

    @rx.event
    def set_tts_state(self, state: str) -> None:
        self.tts_state = state
        if state == "idle":
            self.tts_message_id = ""
