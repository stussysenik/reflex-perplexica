"""Temporal worker entrypoint — the deploy `worker` service runs this.

python -m reflex_perplexica.workflows.worker
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from typing import Any

from temporalio.client import Client
from temporalio.contrib.pydantic import pydantic_data_converter
from temporalio.worker import Worker

from reflex_perplexica.config import get_settings
from reflex_perplexica.observability import init_tracing
from reflex_perplexica.workflows import activities as act
from reflex_perplexica.workflows.research import ResearchWorkflow

_ACTIVITIES: list[Callable[..., Any]] = [
    act.classify,
    act.plan,
    act.web_search,
    act.scrape_url,
    act.uploads_search,
    act.widget,
    act.synthesize,
    act.suggest,
    act.persist,
]


async def connect() -> Client:
    settings = get_settings()
    return await Client.connect(
        settings.temporal_host,
        namespace=settings.temporal_namespace,
        data_converter=pydantic_data_converter,
    )


async def main() -> None:
    settings = get_settings()
    init_tracing(settings)
    client = await connect()
    worker = Worker(
        client,
        task_queue=settings.temporal_task_queue,
        workflows=[ResearchWorkflow],
        activities=_ACTIVITIES,
    )
    await worker.run()


if __name__ == "__main__":
    asyncio.run(main())
