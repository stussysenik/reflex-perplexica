"""LLM/embedding client construction from Settings, plus a deterministic test fake.

DSPy owns the prompt programs (classifier/planner/synthesizer/suggester); its LM is
configured process-wide here. LangChain provides the chat/embedding clients the
synthesis graph and providers use. Everything reads the OpenAI-compatible endpoint
from `config.Settings`, so switching provider (GLM Modal ↔ NVIDIA NIM) is config-only.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any, Literal, TypeVar

import dspy
from langchain_openai import ChatOpenAI, OpenAIEmbeddings

from reflex_perplexica.config import Settings, get_settings

Lane = Literal["instant", "quality"]

_T = TypeVar("_T")


def get_current_time_str() -> str:
    """Format the current UTC date and day of week: 'Current UTC Date: YYYY-MM-DD (DayOfWeek)'."""
    now = datetime.now(timezone.utc)  # noqa: UP017
    return f"Current UTC Date: {now.strftime('%Y-%m-%d')} ({now.strftime('%A')})"


_dspy_configured = False
_fake_installed = False


def _lane_params(s: Settings, lane: Lane) -> tuple[str, str, str]:
    """(model, base_url, api_key) for a lane; instant silently resolves to quality
    when unconfigured so a missing key can never break a request."""
    if lane == "instant" and s.instant_enabled:
        return s.instant_model, s.instant_base_url, s.cerebras_api_key
    return s.llm_model, s.llm_base_url, s.llm_api_key


def lane_for_mode(mode: str) -> Lane:
    return "instant" if mode == "speed" else "quality"


def configure_dspy(settings: Settings | None = None) -> None:
    """Point DSPy's global LM at the quality lane (instant is scoped per call)."""
    global _dspy_configured, _fake_installed
    s = settings or get_settings()
    dspy.configure(
        lm=dspy.LM(
            f"openai/{s.llm_model}",
            api_base=s.llm_base_url,
            api_key=s.llm_api_key,
            model_type="chat",
        )
    )
    _dspy_configured = True
    _fake_installed = False


@contextmanager
def lane_context(lane: Lane) -> Iterator[None]:
    """Scoped DSPy LM override for a lane.

    No-op when the lane resolves to the global quality LM or when a test fake is
    installed (the fake must serve every lane deterministically).
    """
    s = get_settings()
    if _fake_installed or lane == "quality" or not s.instant_enabled:
        yield
        return
    model, base_url, api_key = _lane_params(s, lane)
    with dspy.context(
        lm=dspy.LM(f"openai/{model}", api_base=base_url, api_key=api_key, model_type="chat")
    ):
        yield


def forward_in_lane(lane: Lane, fn: Callable[..., _T], /, *args: Any, **kwargs: Any) -> _T:
    """Run a synchronous DSPy forward under a lane. dspy.context is thread-local,
    so this must be the function handed to asyncio.to_thread, not applied outside it."""
    with lane_context(lane):
        return fn(*args, **kwargs)


def ensure_dspy() -> None:
    if not _dspy_configured:
        configure_dspy()


def chat_model(*, temperature: float = 0.0, lane: Lane = "quality") -> ChatOpenAI:
    s = get_settings()
    model, base_url, api_key = _lane_params(s, lane)
    return ChatOpenAI(
        model=model,
        base_url=base_url,
        api_key=api_key,  # type: ignore[arg-type]
        temperature=temperature,
    )


def embeddings() -> OpenAIEmbeddings:
    s = get_settings()
    return OpenAIEmbeddings(  # type: ignore[call-arg]  # runtime accepts base_url/api_key
        model=s.embedding_model,
        base_url=s.resolved_embedding_base_url,
        api_key=s.resolved_embedding_api_key,
    )


async def embed_texts(texts: list[str]) -> list[list[float]]:
    """Embed a batch of texts (1024-dim per the configured model)."""
    return await embeddings().aembed_documents(texts)


async def embed_query(text: str) -> list[float]:
    return await embeddings().aembed_query(text)


# ── Test seam ─────────────────────────────────────────────────────────────────
def configure_fake_dspy(responses: list[dict[str, Any]] | dict[str, Any]) -> Any:
    """Install a deterministic DSPy LM that honors signatures, for unit tests.

    `responses` maps output-field names to values (one dict per sequential call,
    or a single dict reused). Returns the fake LM so tests can assert on it.
    """
    from dspy.utils.dummies import DummyLM

    global _dspy_configured, _fake_installed
    answers = responses if isinstance(responses, list) else [responses]
    lm = DummyLM(answers)
    dspy.configure(lm=lm)
    _dspy_configured = True
    _fake_installed = True
    return lm
