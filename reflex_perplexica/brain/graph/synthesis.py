"""LangGraph answer-synthesis: plan → gather → draft → cite → verify.

Runs inside a single Temporal `synthesize` activity. Input is the query plus the
sources gathered by the research loop; output is a validated list of typed blocks
(a `TextBlock` with inline `[n]` markers followed by the `SourceBlock`s those
markers resolve to). `cite` and `verify` are pure and unit-tested directly.
"""

from __future__ import annotations

import re
from typing import Any, TypedDict, cast

from langgraph.graph import END, START, StateGraph

from reflex_perplexica.brain.programs import get_synthesizer
from reflex_perplexica.models.blocks import Block, SourceBlock, TextBlock

_MAX_SOURCES = 8
_CITATION_RE = re.compile(r"\[(\d+)\]")


class SynthesisState(TypedDict, total=False):
    query: str
    sources: list[SourceBlock]  # candidate sources gathered by research
    ranked: list[SourceBlock]  # after plan (indexed 1..n)
    sources_text: str  # numbered block for the synthesizer
    answer_text: str  # raw draft
    blocks: list[Block]  # final validated output


def _plan(state: SynthesisState) -> SynthesisState:
    sources = state.get("sources", [])[:_MAX_SOURCES]
    ranked = [
        SourceBlock(index=i + 1, title=s.title, url=s.url, snippet=s.snippet)
        for i, s in enumerate(sources)
    ]
    return {"ranked": ranked}


def _gather(state: SynthesisState) -> SynthesisState:
    lines = [
        f"[{s.index}] {s.title} — {s.url} — {s.snippet}".strip() for s in state.get("ranked", [])
    ]
    return {"sources_text": "\n".join(lines)}


def _draft(state: SynthesisState) -> SynthesisState:
    answer = get_synthesizer().forward(
        query=state.get("query", ""), sources=state.get("sources_text", "")
    )
    return {"answer_text": answer}


def _cite(state: SynthesisState) -> SynthesisState:
    return {"blocks": attach_citations(state.get("answer_text", ""), state.get("ranked", []))}


def _verify(state: SynthesisState) -> SynthesisState:
    return {"blocks": validate_blocks(state.get("blocks", []))}


def attach_citations(answer_text: str, sources: list[SourceBlock]) -> list[Block]:
    """Build the answer's block sequence: the text, then every source it cites.

    Only sources actually referenced by a `[n]` marker are attached, ordered by
    their index, so the client's `[n]` → SourceBlock resolution holds.
    """
    cited_indices = {int(m) for m in _CITATION_RE.findall(answer_text)}
    by_index = {s.index: s for s in sources}
    attached = [by_index[i] for i in sorted(cited_indices) if i in by_index]
    blocks: list[Block] = [TextBlock(content=answer_text.strip())]
    blocks.extend(attached)
    return blocks


def validate_blocks(blocks: list[Block]) -> list[Block]:
    """Drop any block that fails schema re-validation, and strip dangling markers.

    A `[n]` in the text with no matching `SourceBlock` is removed so the client
    never shows an unresolvable citation.
    """
    valid: list[Block] = []
    for block in blocks:
        try:
            valid.append(block.__class__.model_validate(block.model_dump()))
        except Exception:
            continue
    source_indices = {b.index for b in valid if isinstance(b, SourceBlock)}
    for block in valid:
        if isinstance(block, TextBlock):
            block.content = _CITATION_RE.sub(
                lambda m: m.group(0) if int(m.group(1)) in source_indices else "", block.content
            ).strip()
    return valid


def build_graph() -> Any:
    """Compile the synthesis StateGraph."""
    g = StateGraph(SynthesisState)
    g.add_node("plan", _plan)
    g.add_node("gather", _gather)
    g.add_node("draft", _draft)
    g.add_node("cite", _cite)
    g.add_node("verify", _verify)
    g.add_edge(START, "plan")
    g.add_edge("plan", "gather")
    g.add_edge("gather", "draft")
    g.add_edge("draft", "cite")
    g.add_edge("cite", "verify")
    g.add_edge("verify", END)
    return g.compile()


def synthesize(query: str, sources: list[SourceBlock]) -> list[Block]:
    """Run the graph end-to-end and return the validated answer blocks."""
    graph = build_graph()
    result = graph.invoke({"query": query, "sources": sources})
    return cast("list[Block]", result.get("blocks", []))
