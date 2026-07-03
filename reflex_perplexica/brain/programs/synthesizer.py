"""DSPy synthesizer: writes a cited answer grounded in numbered sources."""

from __future__ import annotations

import dspy


class Synthesize(dspy.Signature):
    """Write a clear, well-structured answer grounded ONLY in the numbered sources.

    Cite claims inline with `[n]` markers matching the source numbers. Do not
    invent facts or cite sources that are not listed.
    """

    query: str = dspy.InputField()
    sources: str = dspy.InputField(desc="numbered sources: '[1] title — url — snippet' per line")
    answer: str = dspy.OutputField(desc="markdown answer with inline [n] citation markers")


class Synthesizer(dspy.Module):
    def __init__(self) -> None:
        super().__init__()
        self.draft = dspy.ChainOfThought(Synthesize)

    def forward(self, query: str, sources: str) -> str:
        return str(self.draft(query=query, sources=sources).answer).strip()
