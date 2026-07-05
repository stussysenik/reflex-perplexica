"""Tracing — LangSmith + Langfuse over every LLM/tool call, strictly fail-open.

LangSmith is enabled by exporting the `LANGCHAIN_*` env contract; LangChain and
LangGraph instrument themselves from it, so the synthesis graph traces without
call-site changes. Langfuse gets explicit spans via `traced(...)` at each Temporal
activity. Spans carry the workflow id (as the Langfuse session) and run id, so one
query correlates into one trace tree in both backends.

Per the observability spec, tracing must never break a request: init and emit
failures log at WARNING and are otherwise swallowed.
"""

from __future__ import annotations

import logging
import os
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

from reflex_perplexica.config import Settings, get_settings

_logger = logging.getLogger(__name__)

_langfuse: Any = None
_initialized = False


def init_tracing(settings: Settings | None = None) -> None:
    """Configure both backends from Settings. Idempotent; safe to call at boot."""
    global _langfuse, _initialized
    if _initialized:
        return
    s = settings or get_settings()
    if s.langsmith_enabled:
        os.environ.setdefault("LANGCHAIN_TRACING_V2", "true")
        os.environ.setdefault("LANGCHAIN_API_KEY", s.langsmith_api_key)
        os.environ.setdefault("LANGCHAIN_PROJECT", s.langsmith_project)
    if s.langfuse_enabled:
        try:
            from langfuse import Langfuse

            _langfuse = Langfuse(
                public_key=s.langfuse_public_key,
                secret_key=s.langfuse_secret_key,
                host=s.langfuse_host or None,
            )
        except Exception:
            _logger.warning("Langfuse init failed; continuing untraced", exc_info=True)
            _langfuse = None
    _initialized = True


def reset_tracing() -> None:
    """Test seam: drop clients so init_tracing can run again with new settings."""
    global _langfuse, _initialized
    _langfuse = None
    _initialized = False


@contextmanager
def traced(name: str, *, workflow_id: str = "", run_id: str = "") -> Iterator[None]:
    """Span around one LLM/tool call. A no-op when Langfuse is off; never raises."""
    if _langfuse is None:
        yield
        return
    cm = None
    try:
        cm = _langfuse.start_as_current_span(name=name)
        span = cm.__enter__()
        if workflow_id:
            span.update_trace(session_id=workflow_id, metadata={"run_id": run_id})
    except Exception:
        _logger.warning("Langfuse span emit failed for %s", name, exc_info=True)
        cm = None
    try:
        yield
    finally:
        if cm is not None:
            try:
                cm.__exit__(None, None, None)
            except Exception:
                _logger.warning("Langfuse span close failed for %s", name, exc_info=True)
