"""DSPy program factories — load the checked-in compiled artifacts when present.

Callers configure the DSPy LM once (brain.llm.ensure_dspy) then use these.
"""

from __future__ import annotations

from pathlib import Path

from reflex_perplexica.brain.programs.classifier import Classifier
from reflex_perplexica.brain.programs.planner import Planner
from reflex_perplexica.brain.programs.suggester import Suggester
from reflex_perplexica.brain.programs.synthesizer import Synthesizer

COMPILED_DIR = Path(__file__).with_name("compiled")


def _load(module: object, name: str) -> object:
    artifact = COMPILED_DIR / f"{name}.json"
    if artifact.exists():
        module.load(str(artifact))  # type: ignore[attr-defined]
    return module


def get_classifier() -> Classifier:
    return _load(Classifier(), "classifier")  # type: ignore[return-value]


def get_planner() -> Planner:
    return _load(Planner(), "planner")  # type: ignore[return-value]


def get_synthesizer() -> Synthesizer:
    return _load(Synthesizer(), "synthesizer")  # type: ignore[return-value]


def get_suggester() -> Suggester:
    return _load(Suggester(), "suggester")  # type: ignore[return-value]


__all__ = [
    "Classifier",
    "Planner",
    "Suggester",
    "Synthesizer",
    "get_classifier",
    "get_planner",
    "get_suggester",
    "get_synthesizer",
]
