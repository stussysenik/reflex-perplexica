"""Temporal activities — every side effect lives here (LLM, search, scrape, DB).

Activities are retried/timed-out by the workflow at call sites. DSPy `.forward`
calls are synchronous network work, so they run in a thread to avoid blocking the
worker event loop. Inputs/outputs are Pydantic models carried by Temporal's
pydantic data converter.
"""

from __future__ import annotations

import asyncio

from pydantic import BaseModel
from temporalio import activity

from reflex_perplexica.brain.graph.synthesis import synthesize as run_synthesis
from reflex_perplexica.brain.llm import embed_query, ensure_dspy
from reflex_perplexica.brain.programs import get_classifier, get_planner, get_suggester
from reflex_perplexica.brain.providers import scrape as scrape_provider
from reflex_perplexica.brain.providers import searxng, widgets
from reflex_perplexica.brain.providers.searxng import SearchResult, SearchVariant
from reflex_perplexica.db.repos import chats as chats_repo
from reflex_perplexica.db.repos import uploads as uploads_repo
from reflex_perplexica.models.blocks import (
    Block,
    SourceBlock,
    SuggestionBlock,
    WidgetBlock,
    WidgetKind,
)
from reflex_perplexica.models.classify import Classification, Plan
from reflex_perplexica.models.record import Message, Role


# ── activity payload wrappers (Temporal args are single values) ──────────────
class PlanRequest(BaseModel):
    query: str
    gathered: str
    iteration: int
    available_actions: list[str]


class SearchRequest(BaseModel):
    query: str
    variant: SearchVariant = SearchVariant.web


class ScrapeRequest(BaseModel):
    url: str


class UploadsSearchRequest(BaseModel):
    chat_id: str
    query: str


class WidgetRequest(BaseModel):
    kind: WidgetKind
    query: str


class SynthesizeRequest(BaseModel):
    query: str
    sources: list[SearchResult]


class SuggestRequest(BaseModel):
    query: str
    answer: str


class PersistRequest(BaseModel):
    chat_id: str
    query: str
    blocks: list[Block]
    sources: list[SourceBlock]


class Results(BaseModel):
    results: list[SearchResult] = []


class Blocks(BaseModel):
    blocks: list[Block] = []


@activity.defn
async def classify(query: str, chat_context: str = "") -> Classification:
    ensure_dspy()
    return await asyncio.to_thread(get_classifier().forward, query, chat_context)


@activity.defn
async def plan(req: PlanRequest) -> Plan:
    ensure_dspy()
    return await asyncio.to_thread(
        get_planner().forward, req.query, req.gathered, req.iteration, req.available_actions
    )


@activity.defn
async def web_search(req: SearchRequest) -> Results:
    return Results(results=await searxng.search(req.query, req.variant))


@activity.defn
async def scrape_url(req: ScrapeRequest) -> Results:
    doc = await scrape_provider.scrape(req.url)
    snippet = doc.text[:500]
    return Results(results=[SearchResult(title=doc.title or req.url, url=req.url, snippet=snippet)])


@activity.defn
async def uploads_search(req: UploadsSearchRequest) -> Results:
    embedding = await embed_query(req.query)
    chunks = await uploads_repo.knn_search(req.chat_id, embedding, k=5)
    return Results(
        results=[
            SearchResult(
                title="Uploaded document",
                url=f"upload://{c.upload_id}#{c.ordinal}",
                snippet=c.content[:500],
                engine="uploads",
            )
            for c in chunks
        ]
    )


@activity.defn
async def widget(req: WidgetRequest) -> WidgetBlock | None:
    return await widgets.fetch_widget(req.kind, req.query)


@activity.defn
async def synthesize(req: SynthesizeRequest) -> Blocks:
    ensure_dspy()
    sources = [
        SourceBlock(index=i + 1, title=r.title, url=r.url, snippet=r.snippet)
        for i, r in enumerate(req.sources)
    ]
    blocks = await asyncio.to_thread(run_synthesis, req.query, sources)
    return Blocks(blocks=blocks)


@activity.defn
async def suggest(req: SuggestRequest) -> SuggestionBlock | None:
    ensure_dspy()
    questions = await asyncio.to_thread(get_suggester().forward, req.query, req.answer)
    return SuggestionBlock(questions=questions) if questions else None


@activity.defn
async def persist(req: PersistRequest) -> str:
    message = await chats_repo.add_message(
        req.chat_id,
        Message(role=Role.assistant, query=req.query, blocks=req.blocks, sources=req.sources),
    )
    return message.id
