"""Durability red/green: SIGKILL the worker mid-research, restart, assert resume.

Requires a real Temporal server (dev stack). The workflow starts, its first `plan`
activity blocks, we `kill -9` the worker, start a fresh one, and assert the
workflow resumes from history and completes with the answer intact — proving no
in-memory-only state is load-bearing.
"""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import uuid
from pathlib import Path

import pytest
from temporalio.client import Client
from temporalio.contrib.pydantic import pydantic_data_converter

from reflex_perplexica.models.blocks import EventKind, TextBlock
from reflex_perplexica.models.record import DEFAULT_MODE_CONFIGS
from reflex_perplexica.workflows.research import ResearchInput, ResearchWorkflow

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]

_HOST = os.environ.get("TEMPORAL_HOST", "localhost:7233")
_REPO_ROOT = Path(__file__).resolve().parents[2]


def _spawn_worker(task_queue: str, marker: Path) -> subprocess.Popen[bytes]:
    env = {**os.environ, "TASK_QUEUE": task_queue, "MARKER": str(marker), "TEMPORAL_HOST": _HOST}
    return subprocess.Popen(
        [sys.executable, "-m", "tests.integration._durability_worker"],
        cwd=str(_REPO_ROOT),
        env=env,
    )


async def _wait_for_marker(marker: Path, timeout: float = 30.0) -> bool:
    import asyncio

    for _ in range(int(timeout * 5)):
        if marker.exists():
            return True
        await asyncio.sleep(0.2)
    return False


async def test_worker_crash_mid_research_resumes(tmp_path: Path) -> None:
    try:
        client = await Client.connect(_HOST, data_converter=pydantic_data_converter)
    except Exception as exc:
        pytest.skip(f"Temporal unreachable at {_HOST}: {exc}")

    task_queue = f"durability-{uuid.uuid4().hex[:8]}"
    marker = tmp_path / "started.marker"
    chat_id = f"dur-{uuid.uuid4().hex[:8]}"

    worker1 = _spawn_worker(task_queue, marker)
    try:
        handle = await client.start_workflow(
            ResearchWorkflow.run,
            ResearchInput(
                chat_id=chat_id,
                query="why?",
                mode="balanced",
                mode_config=DEFAULT_MODE_CONFIGS["balanced"],
            ),
            id=f"research-{chat_id}",
            task_queue=task_queue,
        )
        assert await _wait_for_marker(marker), "worker never reached the blocking activity"
        # RED: kill the worker mid-activity.
        worker1.send_signal(signal.SIGKILL)
        worker1.wait(timeout=10)
    finally:
        if worker1.poll() is None:
            worker1.kill()

    # GREEN: a fresh worker resumes from history (marker exists → plan returns fast).
    worker2 = _spawn_worker(task_queue, marker)
    try:
        result = await handle.result()
        events = await handle.query(ResearchWorkflow.stream)
    finally:
        worker2.send_signal(signal.SIGKILL)
        worker2.wait(timeout=10)

    assert result == chat_id
    kinds = [e.kind for e in events]
    assert EventKind.completed in kinds
    assert any(isinstance(e.block, TextBlock) and "[1]" in e.block.content for e in events)
