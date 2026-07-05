"""Config contract: fail-fast on missing required env, sane resolution otherwise."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from reflex_perplexica.config import Settings


def test_missing_llm_api_key_fails_fast(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    with pytest.raises(ValidationError) as exc:
        Settings(_env_file=None, _env_file_encoding=None)  # type: ignore[call-arg]
    assert "llm_api_key" in str(exc.value)


def test_embedding_falls_back_to_llm_provider() -> None:
    s = Settings(_env_file=None, llm_api_key="sk-x")  # type: ignore[call-arg]
    assert s.resolved_embedding_base_url == s.llm_base_url
    assert s.resolved_embedding_api_key == "sk-x"


def test_observability_disabled_without_keys() -> None:
    s = Settings(_env_file=None, llm_api_key="sk-x")  # type: ignore[call-arg]
    assert s.langfuse_enabled is False
    assert s.langsmith_enabled is False


def test_gate_disabled_when_password_unset() -> None:
    s = Settings(_env_file=None, llm_api_key="sk-x")  # type: ignore[call-arg]
    assert s.gate_password == ""
    assert s.gate_enabled is False


def test_gate_enabled_from_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FYOA_GATE_PASSWORD", "hunter2")
    s = Settings(_env_file=None, llm_api_key="sk-x")  # type: ignore[call-arg]
    assert s.gate_password == "hunter2"
    assert s.gate_enabled is True


def test_langfuse_enabled_when_keys_present() -> None:
    s = Settings(  # type: ignore[call-arg]
        _env_file=None,
        llm_api_key="sk-x",
        langfuse_public_key="pk",
        langfuse_secret_key="sk",
    )
    assert s.langfuse_enabled is True
