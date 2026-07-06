"""DSPy planner: picks the next research actions (run in parallel) or stops."""

from __future__ import annotations

import dspy
from pydantic import BaseModel

from reflex_perplexica.brain.llm import get_current_time_str
from reflex_perplexica.models.classify import Action, ActionType, Plan

_VALID = {a.value for a in ActionType}


class PlannerAction(BaseModel):
    """LLM-facing action shape (str type, decoupled from the ActionType enum)."""

    type: str
    query: str = ""
    url: str = ""


class PlanActions(dspy.Signature):
    """Choose the next research actions to run in parallel, or emit `done` to stop.

    Prefer breadth early (web/academic/discussion searches), then `scrape_url` on
    promising results. Emit a single `done` action when the gathered context is
    sufficient to answer.
    """

    query: str = dspy.InputField()
    gathered: str = dspy.InputField(desc="summary of results gathered so far; may be empty")
    iteration: int = dspy.InputField(desc="0-based iteration number")
    available_actions: str = dspy.InputField(desc="comma-separated allowed action types")
    current_time: str = dspy.InputField(
        desc="current date and day of week (e.g., Current UTC Date: YYYY-MM-DD (DayOfWeek))"
    )
    actions: list[PlannerAction] = dspy.OutputField(
        desc="actions to run next; a single {type: done} stops the loop"
    )


class Planner(dspy.Module):
    def __init__(self) -> None:
        super().__init__()
        self.plan = dspy.Predict(PlanActions)

    def forward(
        self, query: str, gathered: str, iteration: int, available_actions: list[str]
    ) -> Plan:
        raw = self.plan(
            query=query,
            gathered=gathered,
            iteration=iteration,
            available_actions=", ".join(available_actions),
            current_time=get_current_time_str(),
        )
        allowed = set(available_actions)
        actions: list[Action] = []
        for a in raw.actions:
            kind = (a.type or "").strip()
            if kind not in _VALID or kind not in allowed:
                continue
            actions.append(Action(type=ActionType(kind), query=a.query, url=a.url))
        return Plan(actions=actions)
