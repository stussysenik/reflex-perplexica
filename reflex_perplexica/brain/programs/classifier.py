"""DSPy classifier: routes a query before research begins."""

from __future__ import annotations

import dspy

from reflex_perplexica.models.classify import Classification, WidgetFlags


class ClassifyQuery(dspy.Signature):
    """Classify a search query before research begins.

    Decide whether it can be answered directly (skip_search), rewrite follow-ups
    into a standalone query, hint academic/discussion source domains, and flag
    live-data widgets (weather/stock/calculation).
    """

    query: str = dspy.InputField()
    chat_context: str = dspy.InputField(desc="prior conversation turns; may be empty")
    skip_search: bool = dspy.OutputField(desc="True if answerable without web search")
    standalone_query: str = dspy.OutputField(desc="query rewritten to stand alone")
    academic: bool = dspy.OutputField(desc="favor academic sources")
    discussion: bool = dspy.OutputField(desc="favor forum/discussion sources")
    weather: bool = dspy.OutputField(desc="asks for a weather forecast")
    stock: bool = dspy.OutputField(desc="asks for a stock/ticker quote")
    calculation: bool = dspy.OutputField(desc="asks to compute a numeric expression")


class Classifier(dspy.Module):
    def __init__(self) -> None:
        super().__init__()
        self.classify = dspy.Predict(ClassifyQuery)

    def forward(self, query: str, chat_context: str = "") -> Classification:
        p = self.classify(query=query, chat_context=chat_context)
        return Classification(
            skip_search=bool(p.skip_search),
            standalone_query=(p.standalone_query or query).strip() or query,
            academic=bool(p.academic),
            discussion=bool(p.discussion),
            widgets=WidgetFlags(
                weather=bool(p.weather),
                stock=bool(p.stock),
                calculation=bool(p.calculation),
            ),
        )
