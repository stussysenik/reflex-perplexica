"""ResearchWorkflow orchestration via Temporal's in-process time-skipping server.

Uses mocked activities (no LLM/DB/network), so it verifies the durable control
flow itself: classify → planner loop → parallel actions → synthesis → persist,
and that typed blocks stream through the query. Skips if the test server can't
start (e.g. offline CI without the cached binary).
"""

from __future__ import annotations

import pytest
from temporalio import activity
from temporalio.contrib.pydantic import pydantic_data_converter
from temporalio.testing import WorkflowEnvironment
from temporalio.worker import Worker

from reflex_perplexica.models.blocks import (
    EventKind,
    SourceBlock,
    SuggestionBlock,
    TextBlock,
)
from reflex_perplexica.models.classify import Action, ActionType, Classification, Plan
from reflex_perplexica.models.record import DEFAULT_MODE_CONFIGS
from reflex_perplexica.states.chat import turn_workflow_id
from reflex_perplexica.workflows import activities as act
from reflex_perplexica.workflows.research import ResearchInput, ResearchWorkflow

pytestmark = pytest.mark.asyncio


# ── mocked activities (match by name) ────────────────────────────────────────
@activity.defn(name="classify")
async def fake_classify(query: str, chat_context: str = "") -> Classification:
    return Classification(skip_search=False, standalone_query=query)


@activity.defn(name="plan")
async def fake_plan(req: act.PlanRequest) -> Plan:
    if req.iteration == 0:
        return Plan(actions=[Action(type=ActionType.web_search, query=req.query)])
    return Plan(actions=[Action(type=ActionType.done)])


@activity.defn(name="web_search")
async def fake_web_search(req: act.SearchRequest) -> act.Results:
    from reflex_perplexica.brain.providers.searxng import SearchResult

    return act.Results(results=[SearchResult(title="Src", url="https://s.com", snippet="hi")])


@activity.defn(name="synthesize")
async def fake_synthesize(req: act.SynthesizeRequest) -> act.Blocks:
    return act.Blocks(
        blocks=[
            TextBlock(content="Answer [1]."),
            SourceBlock(index=1, title="Src", url="https://s.com"),
        ]
    )


@activity.defn(name="suggest")
async def fake_suggest(req: act.SuggestRequest) -> SuggestionBlock | None:
    return SuggestionBlock(questions=["More?"])


@activity.defn(name="persist")
async def fake_persist(req: act.PersistRequest) -> str:
    return "msg1"


_FAKE_ACTIVITIES = [
    fake_classify,
    fake_plan,
    fake_web_search,
    fake_synthesize,
    fake_suggest,
    fake_persist,
]


async def test_workflow_streams_cited_answer_end_to_end() -> None:
    try:
        env = await WorkflowEnvironment.start_time_skipping(data_converter=pydantic_data_converter)
    except Exception as exc:
        pytest.skip(f"Temporal test server unavailable: {exc}")

    async with env:
        async with Worker(
            env.client,
            task_queue="research",
            workflows=[ResearchWorkflow],
            activities=_FAKE_ACTIVITIES,
        ):
            req = ResearchInput(
                chat_id="c1",
                query="why is the sky blue?",
                mode="balanced",
                mode_config=DEFAULT_MODE_CONFIGS["balanced"],
            )
            handle = await env.client.start_workflow(
                ResearchWorkflow.run, req, id="research-c1", task_queue="research"
            )
            result = await handle.result()
            events = await handle.query(ResearchWorkflow.stream)

    assert result == "c1"
    kinds = [e.kind for e in events]
    assert EventKind.completed in kinds
    text_blocks = [e.block for e in events if isinstance(e.block, TextBlock)]
    assert any("[1]" in t.content for t in text_blocks)
    assert any(isinstance(e.block, SourceBlock) for e in events)
    assert any(isinstance(e.block, SuggestionBlock) for e in events)


async def test_stop_signal_completes_early_with_partial_answer() -> None:
    """Stop is a completion, not a cancellation: the run ends early via the normal
    path and still persists a synthesized answer over whatever was gathered."""
    try:
        env = await WorkflowEnvironment.start_time_skipping(data_converter=pydantic_data_converter)
    except Exception as exc:
        pytest.skip(f"Temporal test server unavailable: {exc}")

    async with env:
        async with Worker(
            env.client,
            task_queue="research",
            workflows=[ResearchWorkflow],
            activities=_FAKE_ACTIVITIES,
        ):
            req = ResearchInput(
                chat_id="cstop",
                query="why is the sky blue?",
                mode="quality",  # would iterate many times if not stopped
                mode_config=DEFAULT_MODE_CONFIGS["quality"],
            )
            handle = await env.client.start_workflow(
                ResearchWorkflow.run, req, id="research-cstop-m1-a0", task_queue="research"
            )
            await handle.signal(ResearchWorkflow.stop)
            result = await handle.result()
            events = await handle.query(ResearchWorkflow.stream)

    kinds = [e.kind for e in events]
    assert result == "cstop"  # completed
    assert EventKind.completed in kinds
    assert EventKind.failed not in kinds
    assert any(e.kind == EventKind.progress and e.step == "Stopped" for e in events)
    assert any(isinstance(e.block, TextBlock) for e in events)  # partial answer persisted


async def test_followup_starts_a_fresh_workflow_run() -> None:
    """Per-turn IDs (D6): a follow-up's distinct user-message ID yields a distinct
    workflow that streams its own fresh events — the fix for the old fixed
    ``research-{chat_id}`` ID, which made follow-ups re-read the completed run."""
    try:
        env = await WorkflowEnvironment.start_time_skipping(data_converter=pydantic_data_converter)
    except Exception as exc:
        pytest.skip(f"Temporal test server unavailable: {exc}")

    def _req(query: str) -> ResearchInput:
        return ResearchInput(
            chat_id="cfollow",
            query=query,
            mode="balanced",
            mode_config=DEFAULT_MODE_CONFIGS["balanced"],
        )

    wid1 = turn_workflow_id("cfollow", "m1", 0)
    wid2 = turn_workflow_id("cfollow", "m2", 0)
    assert wid1 != wid2  # distinct triggering messages ⇒ distinct workflows

    async with env:
        async with Worker(
            env.client,
            task_queue="research",
            workflows=[ResearchWorkflow],
            activities=_FAKE_ACTIVITIES,
        ):
            h1 = await env.client.start_workflow(
                ResearchWorkflow.run, _req("first question"), id=wid1, task_queue="research"
            )
            assert await h1.result() == "cfollow"

            h2 = await env.client.start_workflow(
                ResearchWorkflow.run, _req("follow-up question"), id=wid2, task_queue="research"
            )
            assert await h2.result() == "cfollow"
            events2 = await h2.query(ResearchWorkflow.stream)

    assert EventKind.completed in [e.kind for e in events2]  # follow-up streamed fresh events
