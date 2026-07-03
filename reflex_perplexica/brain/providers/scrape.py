"""Lightweight URL scraper — fetch a page and extract readable text (stdlib only)."""

from __future__ import annotations

from html.parser import HTMLParser

import httpx
from pydantic import BaseModel

# Elements whose text content is noise, not prose.
_SKIP_TAGS = {"script", "style", "noscript", "template", "svg"}
_MAX_CHARS = 20_000


class ScrapedDoc(BaseModel):
    url: str
    title: str = ""
    text: str = ""


class _TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._skip_depth = 0
        self._in_title = False
        self.title = ""
        self._chunks: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in _SKIP_TAGS:
            self._skip_depth += 1
        elif tag == "title":
            self._in_title = True

    def handle_endtag(self, tag: str) -> None:
        if tag in _SKIP_TAGS and self._skip_depth > 0:
            self._skip_depth -= 1
        elif tag == "title":
            self._in_title = False

    def handle_data(self, data: str) -> None:
        if self._skip_depth:
            return
        text = data.strip()
        if not text:
            return
        if self._in_title and not self.title:
            self.title = text
        else:
            self._chunks.append(text)

    def text(self) -> str:
        return " ".join(self._chunks)[:_MAX_CHARS]


def extract_text(html: str) -> tuple[str, str]:
    """Return (title, text) from raw HTML."""
    parser = _TextExtractor()
    parser.feed(html)
    return parser.title, parser.text()


async def scrape(url: str, *, client: httpx.AsyncClient | None = None) -> ScrapedDoc:
    """Fetch a URL and extract its title + readable text."""
    owns = client is None
    http = client or httpx.AsyncClient(timeout=15.0, follow_redirects=True)
    try:
        resp = await http.get(url, headers={"User-Agent": "reflex-perplexica/1.0"})
        resp.raise_for_status()
        title, text = extract_text(resp.text)
        return ScrapedDoc(url=url, title=title, text=text)
    finally:
        if owns:
            await http.aclose()
