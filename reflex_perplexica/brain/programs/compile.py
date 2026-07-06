"""Compile the DSPy programs: attach seed few-shot demos and save artifacts.

Deliberate, scripted, offline (no LLM call) — attaching hand-written demos and
saving is deterministic. Re-run to regenerate `compiled/*.json`:

    python -m reflex_perplexica.brain.programs.compile

The workflow loads these checked-in artifacts at runtime (see __init__.py).
"""

from __future__ import annotations

from pathlib import Path

import dspy

from reflex_perplexica.brain.programs.classifier import Classifier
from reflex_perplexica.brain.programs.planner import Planner
from reflex_perplexica.brain.programs.suggester import Suggester
from reflex_perplexica.brain.programs.synthesizer import Synthesizer

COMPILED_DIR = Path(__file__).with_name("compiled")


def _classifier_demos() -> list[dspy.Example]:
    return [
        dspy.Example(
            query="hi there",
            chat_context="",
            skip_search=True,
            standalone_query="hi there",
            academic=False,
            discussion=False,
            weather=False,
            stock=False,
            calculation=False,
        ).with_inputs("query", "chat_context"),
        dspy.Example(
            query="what about in winter?",
            chat_context="User: best hiking near Zurich? Assistant: [answer about summer trails]",
            skip_search=False,
            standalone_query="best hiking trails near Zurich in winter",
            academic=False,
            discussion=True,
            weather=False,
            stock=False,
            calculation=False,
        ).with_inputs("query", "chat_context"),
        dspy.Example(
            query="weather in Berlin tomorrow",
            chat_context="",
            skip_search=False,
            standalone_query="weather in Berlin tomorrow",
            academic=False,
            discussion=False,
            weather=True,
            stock=False,
            calculation=False,
        ).with_inputs("query", "chat_context"),
    ]


def _planner_demos() -> list[dspy.Example]:
    return [
        dspy.Example(
            query="latest solid-state battery advances",
            gathered="",
            iteration=0,
            available_actions="web_search, academic_search, discussion_search, scrape_url, done",
            current_time="Current UTC Date: 2026-07-05 (Sunday)",
            actions=[
                {"type": "web_search", "query": "solid-state battery advances 2026"},
                {"type": "academic_search", "query": "solid-state electrolyte breakthrough"},
            ],
        ).with_inputs("query", "gathered", "iteration", "available_actions", "current_time"),
        dspy.Example(
            query="latest solid-state battery advances",
            gathered="[several strong sources summarized]",
            iteration=3,
            available_actions="web_search, academic_search, scrape_url, done",
            current_time="Current UTC Date: 2026-07-05 (Sunday)",
            actions=[{"type": "done"}],
        ).with_inputs("query", "gathered", "iteration", "available_actions", "current_time"),
    ]


def _synthesizer_demos() -> list[dspy.Example]:
    return [
        dspy.Example(
            query="who wrote Dune?",
            sources="[1] Dune (novel) — https://en.wikipedia.org/wiki/Dune_(novel) — Frank Herbert, 1965",
            current_time="Current UTC Date: 2026-07-05 (Sunday)",
            answer="*Dune* was written by Frank Herbert and first published in 1965 [1].",
        ).with_inputs("query", "sources", "current_time"),
    ]


def _suggester_demos() -> list[dspy.Example]:
    return [
        dspy.Example(
            query="who wrote Dune?",
            answer="Dune was written by Frank Herbert in 1965 [1].",
            questions=[
                "What awards did Dune win?",
                "How many sequels did Frank Herbert write?",
                "What inspired the world of Dune?",
            ],
        ).with_inputs("query", "answer"),
    ]


def compile_all() -> None:
    COMPILED_DIR.mkdir(parents=True, exist_ok=True)

    clf = Classifier()
    clf.classify.demos = _classifier_demos()
    clf.save(str(COMPILED_DIR / "classifier.json"))

    pln = Planner()
    pln.plan.demos = _planner_demos()
    pln.save(str(COMPILED_DIR / "planner.json"))

    syn = Synthesizer()
    syn.draft.demos = _synthesizer_demos()
    syn.save(str(COMPILED_DIR / "synthesizer.json"))

    sug = Suggester()
    sug.suggest.demos = _suggester_demos()
    sug.save(str(COMPILED_DIR / "suggester.json"))


if __name__ == "__main__":
    compile_all()
    print(f"Compiled artifacts written to {COMPILED_DIR}")
