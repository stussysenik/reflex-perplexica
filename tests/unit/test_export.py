"""PDF export produces a real, parseable PDF containing the answer content."""

from __future__ import annotations

import io

from pypdf import PdfReader

from reflex_perplexica.export import answer_pdf

_SOURCES = [
    {"index": 1, "title": "Paris", "url": "https://en.wikipedia.org/wiki/Paris"},
    {"index": 2, "title": "France", "url": "https://en.wikipedia.org/wiki/France"},
]


def test_answer_pdf_is_parseable_and_contains_content() -> None:
    data = answer_pdf("What is the capital of France?", "Paris is the capital [1].", _SOURCES)
    assert data.startswith(b"%PDF")
    text = PdfReader(io.BytesIO(data)).pages[0].extract_text()
    assert "capital of France" in text
    assert "Paris is the capital" in text
    assert "wikipedia.org/wiki/France" in text


def test_answer_pdf_survives_non_latin1_content() -> None:
    data = answer_pdf("Résumé — naïve", "Answer with em-dash — and “curly quotes”.", [])
    assert data.startswith(b"%PDF")
