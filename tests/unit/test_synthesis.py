"""Synthesis graph: cite attaches sources, verify rejects/repairs, e2e with fake LM."""

from __future__ import annotations

from reflex_perplexica.brain.graph import synthesis
from reflex_perplexica.brain.llm import configure_fake_dspy
from reflex_perplexica.models.blocks import SourceBlock, TextBlock


def _sources() -> list[SourceBlock]:
    return [
        SourceBlock(index=1, title="One", url="https://one.com", snippet="s1"),
        SourceBlock(index=2, title="Two", url="https://two.com", snippet="s2"),
        SourceBlock(index=3, title="Three", url="https://three.com", snippet="s3"),
    ]


def test_cite_attaches_only_referenced_sources_in_order() -> None:
    blocks = synthesis.attach_citations("Claim A [2] and claim B [1].", _sources())
    assert isinstance(blocks[0], TextBlock)
    attached = [b for b in blocks if isinstance(b, SourceBlock)]
    assert [s.index for s in attached] == [1, 2]  # ordered by index, source 3 omitted


def test_verify_strips_dangling_markers() -> None:
    # [9] has no matching source → marker removed; [1] kept.
    blocks = [TextBlock(content="Real [1] and fake [9] cite."), _sources()[0]]
    verified = synthesis.validate_blocks(blocks)
    text = next(b for b in verified if isinstance(b, TextBlock))
    assert "[1]" in text.content and "[9]" not in text.content


def test_graph_end_to_end_with_fake_llm() -> None:
    configure_fake_dspy({"reasoning": "grounded", "answer": "The answer is X [1] and Y [2]."})
    blocks = synthesis.synthesize("why?", _sources())
    text = next(b for b in blocks if isinstance(b, TextBlock))
    assert "[1]" in text.content
    attached = [b for b in blocks if isinstance(b, SourceBlock)]
    assert {s.index for s in attached} == {1, 2}
