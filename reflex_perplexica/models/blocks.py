"""Typed answer blocks and the streaming event envelope — the shared spine.

Answers are a sequence of discriminated-union blocks. Every block validates
against its schema before being streamed (malformed blocks never reach the
client). Text carries inline `[n]` markers that resolve to `SourceBlock.index`.
"""

from __future__ import annotations

from enum import Enum
from typing import Annotated, Literal

from pydantic import BaseModel, Field


class WidgetKind(str, Enum):
    weather = "weather"
    stock = "stock"
    calculation = "calculation"


class TextBlock(BaseModel):
    type: Literal["text"] = "text"
    content: str = ""  # may carry inline [n] citation markers


class SourceBlock(BaseModel):
    type: Literal["source"] = "source"
    index: int = Field(..., ge=1)  # the [n] number, 1-based
    title: str
    url: str
    snippet: str = ""


class SuggestionBlock(BaseModel):
    type: Literal["suggestion"] = "suggestion"
    questions: list[str] = Field(..., min_length=1)


class WidgetBlock(BaseModel):
    type: Literal["widget"] = "widget"
    kind: WidgetKind
    title: str
    # Kind-specific payload (forecast rows, quote fields, calc result/steps).
    data: dict[str, object] = Field(default_factory=dict)


class ResearchStep(BaseModel):
    action: str  # web_search | academic_search | discussion_search | scrape_url | uploads_search
    detail: str = ""  # what is being searched or read (progress substep)
    elapsed_ms: int = 0


class ResearchBlock(BaseModel):
    type: Literal["research"] = "research"
    steps: list[ResearchStep] = Field(default_factory=list)


# Discriminated union — pydantic routes on the `type` literal.
Block = Annotated[
    TextBlock | SourceBlock | SuggestionBlock | WidgetBlock | ResearchBlock,
    Field(discriminator="type"),
]


class Stage(str, Enum):
    """Pipeline stage a stream event is attributed to (progress + failure UX)."""

    classifier = "classifier"
    research = "research"
    answer = "answer"


class EventKind(str, Enum):
    block = "block"  # a new typed block was emitted
    text_delta = "text_delta"  # append text to the current text block (coalesced ~24 chars)
    progress = "progress"  # phase/substep update, no content
    completed = "completed"  # terminal success
    failed = "failed"  # terminal failure


class StreamEvent(BaseModel):
    """One increment of the answer stream.

    Every event carries `stage`, `step`, and `elapsed_ms` for progress
    attribution and live ETA (per design D10). Content rides on `block` or
    `text_delta` depending on `kind`.
    """

    kind: EventKind
    stage: Stage
    step: str = ""
    elapsed_ms: int = 0
    block: Block | None = None
    text_delta: str | None = None
    error: str | None = None
