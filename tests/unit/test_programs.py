"""DSPy program behavior with a deterministic fake LM (no network)."""

from __future__ import annotations

from reflex_perplexica.brain.llm import configure_fake_dspy
from reflex_perplexica.brain.programs import (
    get_classifier,
    get_planner,
    get_suggester,
)
from reflex_perplexica.models.classify import ActionType


def test_classifier_maps_widget_and_reformulation() -> None:
    configure_fake_dspy(
        {
            "skip_search": False,
            "standalone_query": "weather in Berlin tomorrow",
            "academic": False,
            "discussion": False,
            "weather": True,
            "stock": False,
            "calculation": False,
        }
    )
    result = get_classifier().forward(query="and tomorrow?", chat_context="weather in Berlin?")
    assert result.standalone_query == "weather in Berlin tomorrow"
    assert result.widgets.weather is True
    assert result.widgets.any() is True


def test_planner_filters_disallowed_actions() -> None:
    configure_fake_dspy(
        {
            "actions": [
                {"type": "web_search", "query": "x"},
                {"type": "uploads_search", "query": "y"},  # not allowed below → dropped
                {"type": "bogus", "query": "z"},  # invalid → dropped
            ]
        }
    )
    plan = get_planner().forward(
        query="q",
        gathered="",
        iteration=0,
        available_actions=["web_search", "academic_search", "done"],
    )
    assert [a.type for a in plan.actions] == [ActionType.web_search]
    assert plan.is_done is False


def test_planner_done_terminates() -> None:
    configure_fake_dspy({"actions": [{"type": "done"}]})
    plan = get_planner().forward(
        query="q", gathered="lots", iteration=5, available_actions=["web_search", "done"]
    )
    assert plan.is_done is True


def test_suggester_caps_at_five() -> None:
    configure_fake_dspy({"questions": [f"q{i}?" for i in range(8)]})
    qs = get_suggester().forward(query="q", answer="a")
    assert 1 <= len(qs) <= 5


def test_planner_includes_current_date() -> None:
    from reflex_perplexica.brain.llm import get_current_time_str

    lm = configure_fake_dspy({"actions": [{"type": "done"}]})
    get_planner().forward(
        query="test query",
        gathered="test context",
        iteration=1,
        available_actions=["web_search", "done"],
    )
    expected_date = get_current_time_str()
    assert len(lm.history) > 0
    last_call = lm.history[-1]
    message_contents = [msg["content"] for msg in last_call["messages"]]
    assert any(expected_date in content for content in message_contents if content)
