"""Pure research-loop decision logic — no IO, unit-tested independently.

Kept out of the workflow class so the gating/budget rules can be tested without a
Temporal server.
"""

from __future__ import annotations

from reflex_perplexica.brain.providers.searxng import SearchResult, SearchVariant
from reflex_perplexica.models.classify import ActionType
from reflex_perplexica.models.record import ModeConfig

# Search actions map to a SearxNG variant; the rest are handled individually.
SEARCH_VARIANTS: dict[ActionType, SearchVariant] = {
    ActionType.web_search: SearchVariant.web,
    ActionType.academic_search: SearchVariant.academic,
    ActionType.discussion_search: SearchVariant.discussion,
}


def available_actions(has_uploads: bool) -> list[str]:
    """Action types the planner may choose. `uploads_search` only with attachments."""
    actions = ["web_search", "academic_search", "discussion_search", "scrape_url"]
    if has_uploads:
        actions.append("uploads_search")
    actions.append("done")
    return actions


def budget_exceeded(iteration: int, elapsed_ms: int, cfg: ModeConfig) -> bool:
    """Stop the loop when the hard iteration cap or soft ms budget is reached."""
    return iteration >= cfg.max_iterations or elapsed_ms >= cfg.time_budget_ms


def dedupe_results(results: list[SearchResult]) -> list[SearchResult]:
    """Merge results, dropping duplicate URLs (order preserved)."""
    seen: set[str] = set()
    out: list[SearchResult] = []
    for r in results:
        if r.url in seen:
            continue
        seen.add(r.url)
        out.append(r)
    return out


def summarize_gathered(results: list[SearchResult], *, limit: int = 12) -> str:
    """Compact context string handed to the planner between iterations."""
    return "\n".join(f"- {r.title}: {r.snippet[:160]}" for r in results[:limit])
