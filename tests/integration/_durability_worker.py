"""Purpose-built worker for the durability test — deterministic fake activities.

The `plan` activity blocks for a long time on its FIRST ever execution (marked by
a file), so the test can SIGKILL the worker mid-activity. On any later execution
(the marker now exists) it returns immediately, so the restarted worker lets the
workflow finish. All other activities are trivial fakes — no LLM/DB/network.

Run: TASK_QUEUE=... MARKER=/path python -m tests.integration._durability_worker
"""

from __future__ import annotations

import asyncio
import os
import time
from pathlib import Path

from temporalio import activity
from temporalio.client import Client
from temporalio.contrib.pydantic import pydantic_data_converter
from temporalio.worker import Worker

from reflex_perplexica.brain.providers.searxng import SearchResult
from reflex_perplexica.models.blocks import SourceBlock, SuggestionBlock, TextBlock
from reflex_perplexica.models.classify import Action, ActionType, Classification, Plan
from reflex_perplexica.workflows import activities as act
from reflex_perplexica.workflows.research import ResearchWorkflow

_MARKER = Path(os.environ["MARKER"])


@activity.defn(name="classify")
async def classify(query: str, chat_context: str = "") -> Classification:
    return Classification(skip_search=False, standalone_query=query)


@activity.defn(name="plan")
async def plan(req: act.PlanRequest) -> Plan:
    if req.iteration >= 1:
        return Plan(actions=[Action(type=ActionType.done)])
    if not _MARKER.exists():
        # First-ever execution: mark, then block long enough to be SIGKILL'd.
        _MARKER.write_text("started")
        time.sleep(120)
    return Plan(actions=[Action(type=ActionType.web_search, query=req.query)])


@activity.defn(name="web_search")
async def web_search(req: act.SearchRequest) -> act.Results:
    return act.Results(results=[SearchResult(title="Src", url="https://s.com", snippet="hi")])


@activity.defn(name="synthesize")
async def synthesize(req: act.SynthesizeRequest) -> act.Blocks:
    return act.Blocks(
        blocks=[
            TextBlock(content="Answer [1]."),
            SourceBlock(index=1, title="Src", url="https://s.com"),
        ]
    )


@activity.defn(name="suggest")
async def suggest(req: act.SuggestRequest) -> SuggestionBlock | None:
    return SuggestionBlock(questions=["More?"])


@activity.defn(name="persist")
async def persist(req: act.PersistRequest) -> str:
    return "msg1"


async def main() -> None:
    client = await Client.connect(
        os.environ.get("TEMPORAL_HOST", "localhost:7233"),
        data_converter=pydantic_data_converter,
    )
    async with Worker(
        client,
        task_queue=os.environ["TASK_QUEUE"],
        workflows=[ResearchWorkflow],
        activities=[classify, plan, web_search, synthesize, suggest, persist],
    ):
        await asyncio.Event().wait()  # run until killed


if __name__ == "__main__":
    asyncio.run(main())
