"""Client-side helpers to start a research workflow and poll its stream.

Used by the Reflex chat state (section 6): `start_research` kicks off the workflow
keyed by chat id; `poll_stream` reads the `stream` query for new events.
"""

from __future__ import annotations

from temporalio.client import Client, WorkflowHandle
from temporalio.contrib.pydantic import pydantic_data_converter

from reflex_perplexica.config import get_settings
from reflex_perplexica.models.blocks import StreamEvent
from reflex_perplexica.workflows.research import ResearchInput, ResearchWorkflow


def workflow_id(chat_id: str) -> str:
    return f"research-{chat_id}"


async def get_client() -> Client:
    settings = get_settings()
    return await Client.connect(
        settings.temporal_host,
        namespace=settings.temporal_namespace,
        data_converter=pydantic_data_converter,
    )


async def start_research(
    req: ResearchInput, *, client: Client | None = None
) -> WorkflowHandle[ResearchWorkflow, str]:
    """Start (idempotently, keyed by chat id) the research workflow."""
    c = client or await get_client()
    settings = get_settings()
    return await c.start_workflow(
        ResearchWorkflow.run,
        req,
        id=workflow_id(req.chat_id),
        task_queue=settings.temporal_task_queue,
    )


async def poll_stream(chat_id: str, *, client: Client | None = None) -> list[StreamEvent]:
    """Read the current stream-event snapshot for a chat's workflow."""
    c = client or await get_client()
    handle = c.get_workflow_handle(workflow_id(chat_id))
    return await handle.query(ResearchWorkflow.stream)


async def is_done(chat_id: str, *, client: Client | None = None) -> bool:
    c = client or await get_client()
    handle = c.get_workflow_handle(workflow_id(chat_id))
    return await handle.query(ResearchWorkflow.is_done)
