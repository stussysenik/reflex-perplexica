"""Validation contract for the typed spine (blocks, classify, record)."""

from __future__ import annotations

import pytest
from pydantic import TypeAdapter, ValidationError

from reflex_perplexica.db.client import schema_sql
from reflex_perplexica.models import (
    DEFAULT_MODE_CONFIGS,
    Action,
    ActionType,
    Block,
    Classification,
    EventKind,
    Plan,
    SourceBlock,
    Stage,
    StreamEvent,
    SuggestionBlock,
    TextBlock,
    WidgetBlock,
    WidgetKind,
)

_block_adapter: TypeAdapter[Block] = TypeAdapter(Block)


def test_block_union_routes_on_type() -> None:
    txt = _block_adapter.validate_python({"type": "text", "content": "hi [1]"})
    assert isinstance(txt, TextBlock)
    src = _block_adapter.validate_python(
        {"type": "source", "index": 1, "title": "T", "url": "http://x"}
    )
    assert isinstance(src, SourceBlock)
    w = _block_adapter.validate_python({"type": "widget", "kind": "weather", "title": "Berlin"})
    assert isinstance(w, WidgetBlock)
    assert w.kind is WidgetKind.weather


def test_invalid_block_missing_required_field_rejected() -> None:
    # SuggestionBlock requires >=1 question; SourceBlock requires index/title/url.
    with pytest.raises(ValidationError):
        SuggestionBlock(questions=[])
    with pytest.raises(ValidationError):
        SourceBlock(index=0, title="", url="")  # index must be >= 1


def test_stream_event_carries_stage_and_elapsed() -> None:
    ev = StreamEvent(kind=EventKind.text_delta, stage=Stage.answer, elapsed_ms=1200, text_delta="x")
    assert ev.stage is Stage.answer and ev.elapsed_ms == 1200


def test_classification_safe_default_is_full_research_no_widgets() -> None:
    c = Classification.safe_default("why is the sky blue?")
    assert c.skip_search is False
    assert c.widgets.any() is False
    assert c.standalone_query == "why is the sky blue?"


def test_plan_done_semantics() -> None:
    assert Plan(actions=[Action(type=ActionType.done)]).is_done is True
    assert Plan(actions=[]).is_done is True
    assert Plan(actions=[Action(type=ActionType.web_search, query="q")]).is_done is False


def test_default_mode_configs_match_reference() -> None:
    assert DEFAULT_MODE_CONFIGS["speed"].max_iterations == 2
    assert DEFAULT_MODE_CONFIGS["balanced"].max_iterations == 6
    assert DEFAULT_MODE_CONFIGS["quality"].max_iterations == 25
    assert DEFAULT_MODE_CONFIGS["balanced"].time_budget_ms == 16000


def test_schema_defines_hnsw_1024_cosine() -> None:
    sql = schema_sql()
    assert "HNSW" in sql and "DIMENSION 1024" in sql and "DIST COSINE" in sql
    for table in ("chat", "message", "upload", "upload_chunk", "shared_link", "mode_config"):
        assert f"DEFINE TABLE IF NOT EXISTS {table}" in sql
