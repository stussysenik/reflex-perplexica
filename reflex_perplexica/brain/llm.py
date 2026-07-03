"""LLM/embedding client construction from Settings, plus a deterministic test fake.

DSPy owns the prompt programs (classifier/planner/synthesizer/suggester); its LM is
configured process-wide here. LangChain provides the chat/embedding clients the
synthesis graph and providers use. Everything reads the OpenAI-compatible endpoint
from `config.Settings`, so switching provider (GLM Modal ↔ NVIDIA NIM) is config-only.
"""

from __future__ import annotations

from typing import Any

import dspy
from langchain_openai import ChatOpenAI, OpenAIEmbeddings

from reflex_perplexica.config import Settings, get_settings

_dspy_configured = False


def configure_dspy(settings: Settings | None = None) -> None:
    """Point DSPy's global LM at the configured OpenAI-compatible endpoint."""
    global _dspy_configured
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


def ensure_dspy() -> None:
    if not _dspy_configured:
        configure_dspy()


def chat_model(*, temperature: float = 0.0) -> ChatOpenAI:
    s = get_settings()
    return ChatOpenAI(
        model=s.llm_model,
        base_url=s.llm_base_url,
        api_key=s.llm_api_key,  # type: ignore[arg-type]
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

    global _dspy_configured
    answers = responses if isinstance(responses, list) else [responses]
    lm = DummyLM(answers)
    dspy.configure(lm=lm)
    _dspy_configured = True
    return lm
