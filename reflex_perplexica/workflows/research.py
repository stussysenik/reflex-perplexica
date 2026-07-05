"""The durable research workflow.

Deterministic control flow only — every side effect is an activity. State
(accumulated stream events) is exposed via a Temporal query that the chat page
polls. Because the workflow is deterministic and its history is persisted, a
killed-and-restarted worker resumes exactly where it left off.
"""

from __future__ import annotations

import asyncio
from datetime import timedelta

from temporalio import workflow
from temporalio.common import RetryPolicy
from temporalio.exceptions import ActivityError

with workflow.unsafe.imports_passed_through():
    from pydantic import BaseModel

    from reflex_perplexica.brain.providers.searxng import SearchResult
    from reflex_perplexica.models.blocks import (
        Block,
        EventKind,
        SourceBlock,
        Stage,
        StreamEvent,
        TextBlock,
        WidgetBlock,
        WidgetKind,
    )
    from reflex_perplexica.models.classify import ActionType, Classification
    from reflex_perplexica.models.record import ModeConfig
    from reflex_perplexica.workflows import activities as act
    from reflex_perplexica.workflows.planning import (
        SEARCH_VARIANTS,
        available_actions,
        budget_exceeded,
        dedupe_results,
        summarize_gathered,
    )

_FAST = timedelta(seconds=30)
_SLOW = timedelta(seconds=90)
_RETRY = RetryPolicy(maximum_attempts=3)
_SEARCH_RETRY = RetryPolicy(maximum_attempts=4)


class ResearchInput(BaseModel):
    chat_id: str
    query: str
    mode: str = "balanced"
    mode_config: ModeConfig
    has_uploads: bool = False
    chat_context: str = ""


@workflow.defn
class ResearchWorkflow:
    def __init__(self) -> None:
        self._events: list[StreamEvent] = []
        self._done = False
        self._stop_requested = False

    @workflow.query
    def stream(self) -> list[StreamEvent]:
        """Snapshot of stream events so far (polled by the chat page)."""
        return self._events

    @workflow.query
    def is_done(self) -> bool:
        return self._done

    @workflow.signal
    def stop(self) -> None:
        """Request early completion. Honored at the next activity boundary: the
        research loop stops iterating and the workflow proceeds straight to
        synthesis/persist over whatever was gathered — a real completion, not a
        cancellation, so partial output is kept."""
        self._stop_requested = True

    def _elapsed_ms(self, start: object) -> int:
        return int((workflow.now() - start).total_seconds() * 1000)  # type: ignore[operator]

    def _emit(
        self,
        start: object,
        kind: EventKind,
        stage: Stage,
        *,
        step: str = "",
        block: object = None,
        text_delta: str | None = None,
        error: str | None = None,
    ) -> None:
        self._events.append(
            StreamEvent(
                kind=kind,
                stage=stage,
                step=step,
                elapsed_ms=self._elapsed_ms(start),
                block=block,  # type: ignore[arg-type]
                text_delta=text_delta,
                error=error,
            )
        )

    @workflow.run
    async def run(self, req: ResearchInput) -> str:
        start = workflow.now()
        try:
            classification = await self._classify(start, req)
            widget_task = self._start_widgets(req, classification)

            gathered: list[SearchResult] = []
            if not classification.skip_search:
                gathered = await self._research(start, req, classification)

            for wb in await widget_task:
                self._emit(start, EventKind.block, Stage.research, step="widget", block=wb)

            if self._stop_requested:
                self._emit(start, EventKind.progress, Stage.answer, step="Stopped")

            blocks = await self._synthesize(start, req, classification, gathered)
            await self._persist(req, blocks)
            self._emit(start, EventKind.completed, Stage.answer, step="done")
            self._done = True
            return req.chat_id
        except Exception as exc:
            stage = Stage.answer if self._events else Stage.classifier
            self._emit(start, EventKind.failed, stage, step="failed", error=str(exc))
            self._done = True
            raise

    async def _classify(self, start: object, req: ResearchInput) -> Classification:
        self._emit(start, EventKind.progress, Stage.classifier, step="classifying")
        try:
            classification = await workflow.execute_activity(
                act.classify,
                args=[req.query, req.chat_context],
                start_to_close_timeout=_FAST,
                retry_policy=_RETRY,
            )
        except ActivityError:
            # Classifier failed after retries → proceed with a safe default.
            classification = Classification.safe_default(req.query)
        self._emit(start, EventKind.progress, Stage.classifier, step="classified")
        return classification

    def _start_widgets(
        self, req: ResearchInput, classification: Classification
    ) -> asyncio.Future[list[WidgetBlock]]:
        flags = classification.widgets
        kinds = [
            k
            for k, on in (
                (WidgetKind.weather, flags.weather),
                (WidgetKind.stock, flags.stock),
                (WidgetKind.calculation, flags.calculation),
            )
            if on
        ]

        async def gather_widgets() -> list[WidgetBlock]:
            tasks = [
                workflow.execute_activity(
                    act.widget,
                    act.WidgetRequest(kind=k, query=classification.standalone_query),
                    start_to_close_timeout=_FAST,
                    retry_policy=RetryPolicy(maximum_attempts=1),
                )
                for k in kinds
            ]
            return [b for b in await asyncio.gather(*tasks) if b is not None]

        return asyncio.ensure_future(gather_widgets())

    async def _research(
        self, start: object, req: ResearchInput, classification: Classification
    ) -> list[SearchResult]:
        query = classification.standalone_query
        actions_allowed = available_actions(req.has_uploads)
        gathered: list[SearchResult] = []
        iteration = 0
        while not budget_exceeded(iteration, self._elapsed_ms(start), req.mode_config):
            if self._stop_requested:
                break
            plan = await workflow.execute_activity(
                act.plan,
                act.PlanRequest(
                    query=query,
                    gathered=summarize_gathered(gathered),
                    iteration=iteration,
                    available_actions=actions_allowed,
                ),
                start_to_close_timeout=_FAST,
                retry_policy=_RETRY,
            )
            if plan.is_done:
                break
            self._emit(
                start,
                EventKind.progress,
                Stage.research,
                step=f"iteration {iteration + 1}: " + ", ".join(a.type.value for a in plan.actions),
            )
            batches = await asyncio.gather(*[self._run_action(req, query, a) for a in plan.actions])
            gathered = dedupe_results(gathered + [r for batch in batches for r in batch])
            iteration += 1
        return gathered

    async def _run_action(
        self, req: ResearchInput, query: str, action: object
    ) -> list[SearchResult]:
        atype: ActionType = action.type  # type: ignore[attr-defined]
        if atype in SEARCH_VARIANTS:
            res = await workflow.execute_activity(
                act.web_search,
                act.SearchRequest(
                    query=action.query or query,  # type: ignore[attr-defined]
                    variant=SEARCH_VARIANTS[atype],
                ),
                start_to_close_timeout=_SLOW,
                retry_policy=_SEARCH_RETRY,
            )
            return res.results
        if atype is ActionType.scrape_url:
            res = await workflow.execute_activity(
                act.scrape_url,
                act.ScrapeRequest(url=action.url),  # type: ignore[attr-defined]
                start_to_close_timeout=_SLOW,
                retry_policy=_SEARCH_RETRY,
            )
            return res.results
        if atype is ActionType.uploads_search:
            res = await workflow.execute_activity(
                act.uploads_search,
                act.UploadsSearchRequest(chat_id=req.chat_id, query=action.query or query),  # type: ignore[attr-defined]
                start_to_close_timeout=_FAST,
                retry_policy=_RETRY,
            )
            return res.results
        return []

    async def _synthesize(
        self,
        start: object,
        req: ResearchInput,
        classification: Classification,
        gathered: list[SearchResult],
    ) -> list[Block]:
        self._emit(start, EventKind.progress, Stage.answer, step="answering")
        result = await workflow.execute_activity(
            act.synthesize,
            act.SynthesizeRequest(
                query=classification.standalone_query, sources=gathered, mode=req.mode
            ),
            start_to_close_timeout=_SLOW,
            retry_policy=_RETRY,
        )
        blocks = result.blocks
        answer_text = ""
        for block in blocks:
            self._emit(start, EventKind.block, Stage.answer, step="block", block=block)
            if isinstance(block, TextBlock):
                answer_text = block.content

        suggestion = await workflow.execute_activity(
            act.suggest,
            act.SuggestRequest(query=classification.standalone_query, answer=answer_text),
            start_to_close_timeout=_FAST,
            retry_policy=RetryPolicy(maximum_attempts=1),
        )
        if suggestion is not None:
            blocks.append(suggestion)
            self._emit(start, EventKind.block, Stage.answer, step="suggestions", block=suggestion)
        return blocks

    async def _persist(self, req: ResearchInput, blocks: list[Block]) -> None:
        sources = [b for b in blocks if isinstance(b, SourceBlock)]
        await workflow.execute_activity(
            act.persist,
            act.PersistRequest(
                chat_id=req.chat_id,
                query=req.query,
                blocks=blocks,
                sources=sources,
            ),
            start_to_close_timeout=_FAST,
            retry_policy=_RETRY,
        )
