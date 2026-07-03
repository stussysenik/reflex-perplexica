"""Pure research-loop decision logic — gating, budgets, dedup."""

from __future__ import annotations

from reflex_perplexica.brain.providers.searxng import SearchResult
from reflex_perplexica.models.record import DEFAULT_MODE_CONFIGS
from reflex_perplexica.workflows.planning import (
    available_actions,
    budget_exceeded,
    dedupe_results,
)


def test_uploads_search_gated_on_attachments() -> None:
    assert "uploads_search" not in available_actions(has_uploads=False)
    assert "uploads_search" in available_actions(has_uploads=True)
    # `done` is always last / present so the loop can terminate.
    assert available_actions(False)[-1] == "done"


def test_budget_hard_iteration_cap() -> None:
    speed = DEFAULT_MODE_CONFIGS["speed"]  # 2 iters / 7000ms
    assert budget_exceeded(iteration=2, elapsed_ms=10, cfg=speed) is True
    assert budget_exceeded(iteration=1, elapsed_ms=10, cfg=speed) is False


def test_budget_soft_time_stop() -> None:
    balanced = DEFAULT_MODE_CONFIGS["balanced"]  # 6 iters / 16000ms
    assert budget_exceeded(iteration=1, elapsed_ms=16001, cfg=balanced) is True


def test_dedupe_results_by_url() -> None:
    results = [
        SearchResult(title="A", url="https://a.com"),
        SearchResult(title="A2", url="https://a.com"),
        SearchResult(title="B", url="https://b.com"),
    ]
    assert [r.url for r in dedupe_results(results)] == ["https://a.com", "https://b.com"]
