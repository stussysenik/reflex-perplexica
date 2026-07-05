"""Deterministic worker for browser e2e — real persistence, fake LLM/search.

Serves the app's real `research` task queue so `reflex run` + a browser exercise
the genuine streaming path end-to-end, with fixed activity outputs replacing every
network/LLM side effect. `persist` is REAL: the answer lands in SurrealDB, so the
library and permalink flows verify against the sovereign record.

Run: python -m tests.e2e._fake_worker  (Temporal + SurrealDB from the dev stack)
"""

from __future__ import annotations

import asyncio
import os

from temporalio import activity
from temporalio.client import Client
from temporalio.contrib.pydantic import pydantic_data_converter
from temporalio.worker import Worker

from reflex_perplexica.brain.providers.searxng import SearchResult
from reflex_perplexica.models.blocks import SourceBlock, SuggestionBlock, TextBlock, WidgetBlock
from reflex_perplexica.models.classify import Action, ActionType, Classification, Plan
from reflex_perplexica.workflows import activities as act
from reflex_perplexica.workflows.research import ResearchWorkflow

ANSWER = "E2E answer: the sky is blue because of Rayleigh scattering [1]."
SOURCE = SourceBlock(
    index=1,
    title="Rayleigh scattering",
    url="https://en.wikipedia.org/wiki/Rayleigh_scattering",
    snippet="Shorter wavelengths scatter more strongly.",
)


@activity.defn(name="classify")
async def classify(query: str, chat_context: str = "") -> Classification:
    return Classification(skip_search=False, standalone_query=query)


@activity.defn(name="plan")
async def plan(req: act.PlanRequest) -> Plan:
    if req.iteration >= 1:
        return Plan(actions=[Action(type=ActionType.done)])
    return Plan(actions=[Action(type=ActionType.web_search, query=req.query)])


@activity.defn(name="web_search")
async def web_search(req: act.SearchRequest) -> act.Results:
    return act.Results(
        results=[SearchResult(title=SOURCE.title, url=SOURCE.url, snippet=SOURCE.snippet)]
    )


@activity.defn(name="scrape_url")
async def scrape_url(req: act.ScrapeRequest) -> act.Results:
    return act.Results()


@activity.defn(name="uploads_search")
async def uploads_search(req: act.UploadsSearchRequest) -> act.Results:
    return act.Results()


@activity.defn(name="widget")
async def widget(req: act.WidgetRequest) -> WidgetBlock | None:
    return None


@activity.defn(name="synthesize")
async def synthesize(req: act.SynthesizeRequest) -> act.Blocks:
    return act.Blocks(blocks=[TextBlock(content=ANSWER), SOURCE])


@activity.defn(name="suggest")
async def suggest(req: act.SuggestRequest) -> SuggestionBlock | None:
    return SuggestionBlock(questions=["Why are sunsets red?", "What is Mie scattering?"])


async def main() -> None:
    client = await Client.connect(
        os.environ.get("TEMPORAL_HOST", "localhost:7233"),
        data_converter=pydantic_data_converter,
    )
    async with Worker(
        client,
        task_queue="research",
        workflows=[ResearchWorkflow],
        activities=[
            classify,
            plan,
            web_search,
            scrape_url,
            uploads_search,
            widget,
            synthesize,
            suggest,
            act.persist,  # real: writes the record the library/permalink tests read
        ],
    ):
        print("fake worker serving task queue 'research'", flush=True)
        await asyncio.Event().wait()


if __name__ == "__main__":
    asyncio.run(main())
