"""Provider unit tests on recorded fixtures — no network (httpx MockTransport)."""

from __future__ import annotations

import httpx

from reflex_perplexica.brain.providers import scrape, searxng, widgets
from reflex_perplexica.brain.providers.searxng import SearchVariant
from reflex_perplexica.models.blocks import WidgetKind

# ── SearxNG ───────────────────────────────────────────────────────────────────
_SEARX_JSON = {
    "results": [
        {"title": "A", "url": "https://a.com", "content": "snippet a", "engine": "google"},
        {"title": "A dup", "url": "https://a.com", "content": "dup", "engine": "bing"},
        {"title": "B", "url": "https://b.com", "content": "snippet b", "engine": "google"},
    ]
}


def test_parse_results_dedupes_by_url() -> None:
    results = searxng.parse_results(_SEARX_JSON)
    assert [r.url for r in results] == ["https://a.com", "https://b.com"]


async def test_search_uses_json_api_and_variant_engines() -> None:
    captured: dict[str, str] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured.update(dict(request.url.params))
        return httpx.Response(200, json=_SEARX_JSON)

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler), base_url="http://searx")
    results = await searxng.search("q", SearchVariant.academic, client=client)
    await client.aclose()
    assert captured["format"] == "json"
    assert "arxiv" in captured["engines"]
    assert len(results) == 2


# ── scrape ────────────────────────────────────────────────────────────────────
def test_extract_text_strips_scripts_and_reads_title() -> None:
    html = "<html><head><title>Hello</title><script>evil()</script></head>"
    html += "<body><p>Real content here.</p><style>x{}</style></body></html>"
    title, text = scrape.extract_text(html)
    assert title == "Hello"
    assert "Real content here." in text
    assert "evil" not in text and "x{}" not in text


# ── widgets ───────────────────────────────────────────────────────────────────
async def test_calculation_widget_uses_safe_ast() -> None:
    block = await widgets.fetch_widget(WidgetKind.calculation, "what is 2 + 3 * 4?")
    assert block is not None
    assert block.data["result"] == "14"


async def test_calculation_rejects_code_injection() -> None:
    # No arithmetic operators to evaluate → no widget, and never eval'd.
    block = await widgets.fetch_widget(WidgetKind.calculation, "__import__('os').system('ls')")
    assert block is None


async def test_widget_failure_degrades_to_none() -> None:
    def boom(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500)

    client = httpx.AsyncClient(transport=httpx.MockTransport(boom))
    block = await widgets.fetch_widget(WidgetKind.stock, "AAPL stock price", client=client)
    await client.aclose()
    assert block is None


async def test_weather_widget_parses_forecast() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if "geocoding" in request.url.host:
            return httpx.Response(
                200, json={"results": [{"name": "Berlin", "latitude": 52.5, "longitude": 13.4}]}
            )
        return httpx.Response(
            200,
            json={
                "daily": {
                    "time": ["2026-07-02", "2026-07-03"],
                    "temperature_2m_max": [25, 27],
                    "temperature_2m_min": [15, 16],
                    "precipitation_probability_max": [10, 40],
                }
            },
        )

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    block = await widgets.fetch_widget(
        WidgetKind.weather, "weather in Berlin tomorrow", client=client
    )
    await client.aclose()
    assert block is not None and block.kind is WidgetKind.weather
    assert block.data["location"] == "Berlin"
    assert len(block.data["days"]) == 2  # type: ignore[arg-type]
