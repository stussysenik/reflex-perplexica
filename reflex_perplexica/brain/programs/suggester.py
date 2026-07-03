"""DSPy suggester: 3-5 grounded follow-up questions from a finished answer."""

from __future__ import annotations

import dspy


class SuggestFollowups(dspy.Signature):
    """Propose 3 to 5 concise follow-up questions a curious reader would ask next.

    Ground them in the answer and its sources; each should be answerable by a new
    search. Keep them short and standalone.
    """

    query: str = dspy.InputField()
    answer: str = dspy.InputField()
    questions: list[str] = dspy.OutputField(desc="3 to 5 short follow-up questions")


class Suggester(dspy.Module):
    def __init__(self) -> None:
        super().__init__()
        self.suggest = dspy.Predict(SuggestFollowups)

    def forward(self, query: str, answer: str) -> list[str]:
        raw = self.suggest(query=query, answer=answer).questions
        cleaned = [q.strip() for q in raw if q and q.strip()]
        return cleaned[:5]
