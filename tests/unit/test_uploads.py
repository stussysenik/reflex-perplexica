"""Unit tests for uploads processing: chunking and parser validation."""

from __future__ import annotations

import pytest

from reflex_perplexica.brain.providers.uploads import chunk_text, parse_file


def test_chunk_text_basic() -> None:
    text = "abcdefghij"
    # Chunk size 4, overlap 2 -> [abcd, cdef, efgh, ghij]
    chunks = chunk_text(text, chunk_size=4, overlap=2)
    assert chunks == ["abcd", "cdef", "efgh", "ghij"]


def test_chunk_text_short() -> None:
    text = "abc"
    chunks = chunk_text(text, chunk_size=10, overlap=2)
    assert chunks == ["abc"]


def test_parse_txt_file() -> None:
    content = b"hello world"
    text = parse_file("test.txt", "text/plain", content)
    assert text == "hello world"


def test_parse_unsupported_fails() -> None:
    with pytest.raises(ValueError):
        parse_file("test.png", "image/png", b"fake-png-data")
