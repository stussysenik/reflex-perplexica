"""Query classification and the planner's action plan — typed brain outputs."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class WidgetFlags(BaseModel):
    weather: bool = False
    stock: bool = False
    calculation: bool = False

    def any(self) -> bool:
        return self.weather or self.stock or self.calculation


class Classification(BaseModel):
    """Result of classifying a query before research begins."""

    # Answerable without search (greeting, small talk, pure reasoning).
    skip_search: bool = False
    # Standalone reformulation resolving chat-context follow-ups ("what about winter?").
    standalone_query: str
    # Source-domain hints.
    academic: bool = False
    discussion: bool = False
    # Live-data widgets to fetch in parallel with research.
    widgets: WidgetFlags = Field(default_factory=WidgetFlags)

    @classmethod
    def safe_default(cls, query: str) -> Classification:
        """Fallback when the classifier LLM fails: full research, no widgets."""
        return cls(skip_search=False, standalone_query=query)


class ActionType(str, Enum):
    web_search = "web_search"
    academic_search = "academic_search"
    discussion_search = "discussion_search"
    scrape_url = "scrape_url"
    uploads_search = "uploads_search"
    done = "done"


class Action(BaseModel):
    type: ActionType
    query: str = ""  # for the *_search actions and uploads_search
    url: str = ""  # for scrape_url


class Plan(BaseModel):
    """One planner iteration's chosen actions. `done` ends the research loop."""

    actions: list[Action] = Field(default_factory=list)

    @property
    def is_done(self) -> bool:
        return any(a.type is ActionType.done for a in self.actions) or not self.actions
