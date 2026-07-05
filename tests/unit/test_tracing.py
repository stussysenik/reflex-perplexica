"""Tracing degrades gracefully: unreachable/absent backends never break a call."""

from __future__ import annotations

import pytest

from reflex_perplexica.config import Settings
from reflex_perplexica.observability import tracing


@pytest.fixture(autouse=True)
def _fresh_tracing() -> None:
    tracing.reset_tracing()


def _settings(**overrides: object) -> Settings:
    base: dict[str, object] = {"llm_api_key": "k", "_env_file": None}
    base.update(overrides)
    return Settings(**base)  # type: ignore[arg-type]


def test_traced_is_noop_when_disabled() -> None:
    tracing.init_tracing(_settings())
    with tracing.traced("classify", workflow_id="wf-1", run_id="r-1"):
        ran = True
    assert ran


def test_traced_completes_with_unreachable_langfuse() -> None:
    # Keys present but the host is unreachable: the span must fail open and the
    # traced call must still run (observability spec: graceful degradation).
    tracing.init_tracing(
        _settings(
            langfuse_public_key="pk-test",
            langfuse_secret_key="sk-test",
            langfuse_host="http://127.0.0.1:9",  # nothing listens on the discard port
        )
    )
    with tracing.traced("synthesize", workflow_id="wf-1", run_id="r-1"):
        result = 40 + 2
    assert result == 42


def test_init_failure_is_swallowed(monkeypatch: pytest.MonkeyPatch) -> None:
    import langfuse

    def boom(*args: object, **kwargs: object) -> None:
        raise RuntimeError("langfuse down")

    monkeypatch.setattr(langfuse, "Langfuse", boom)
    tracing.init_tracing(_settings(langfuse_public_key="pk", langfuse_secret_key="sk"))
    with tracing.traced("plan"):
        ran = True
    assert ran
