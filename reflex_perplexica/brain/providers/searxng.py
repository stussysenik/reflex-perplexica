"""SearxNG-backed search provider — web / academic / discussion variants.

Returns typed, URL-deduplicated results. A backend failure raises, so the calling
Temporal activity treats it as retryable rather than crashing the workflow.
"""

from __future__ import annotations

from enum import Enum

import httpx
from pydantic import BaseModel

from reflex_perplexica.config import get_settings


class SearchResult(BaseModel):
    title: str
    url: str
    snippet: str = ""
    engine: str = ""


class SearchVariant(str, Enum):
    web = "web"
    academic = "academic"
    discussion = "discussion"


# Variant → SearxNG engine scoping. Academic favors papers; discussion favors forums.
_VARIANT_ENGINES: dict[SearchVariant, str] = {
    SearchVariant.web: "",
    SearchVariant.academic: "arxiv,google scholar,semantic scholar,pubmed",
    SearchVariant.discussion: "reddit,hackernews,stackoverflow",
}


def parse_results(payload: dict[str, object]) -> list[SearchResult]:
    """Parse a SearxNG JSON response into deduped typed results (order preserved)."""
    seen: set[str] = set()
    out: list[SearchResult] = []
    raw = payload.get("results", [])
    if not isinstance(raw, list):
        return out
    for item in raw:
        if not isinstance(item, dict):
            continue
        url = str(item.get("url", "")).strip()
        if not url or url in seen:
            continue
        seen.add(url)
        out.append(
            SearchResult(
                title=str(item.get("title", "")).strip(),
                url=url,
                snippet=str(item.get("content", "")).strip(),
                engine=str(item.get("engine", "")).strip(),
            )
        )
    return out


async def search(
    query: str,
    variant: SearchVariant = SearchVariant.web,
    *,
    count: int = 10,
    client: httpx.AsyncClient | None = None,
) -> list[SearchResult]:
    """Query SearxNG's JSON API and return typed, deduped results."""
    settings = get_settings()
    params: dict[str, str] = {"q": query, "format": "json", "language": "en"}
    engines = _VARIANT_ENGINES[variant]
    if engines:
        params["engines"] = engines

    owns = client is None
    http = client or httpx.AsyncClient(base_url=settings.searxng_url, timeout=15.0)
    try:
        resp = await http.get("/search", params=params)
        resp.raise_for_status()
        return parse_results(resp.json())[:count]
    finally:
        if owns:
            await http.aclose()
