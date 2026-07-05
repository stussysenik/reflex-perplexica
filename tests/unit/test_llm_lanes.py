"""Two-lane model routing: instant lane resolution, scoped override, fallback."""

from __future__ import annotations

import dspy
import pytest

from reflex_perplexica.brain import llm
from reflex_perplexica.config import Settings


def _settings(**overrides: object) -> Settings:
    base: dict[str, object] = {"llm_api_key": "quality-key", "_env_file": None}
    base.update(overrides)
    return Settings(**base)  # type: ignore[arg-type]


def test_instant_disabled_without_key() -> None:
    s = _settings()
    assert not s.instant_enabled
    assert llm._lane_params(s, "instant") == (s.llm_model, s.llm_base_url, "quality-key")


def test_instant_enabled_resolves_cerebras() -> None:
    s = _settings(cerebras_api_key="csk-test")
    assert s.instant_enabled
    assert llm._lane_params(s, "instant") == (
        "zai-glm-4.7",
        "https://api.cerebras.ai/v1",
        "csk-test",
    )
    # quality lane is unaffected by instant configuration
    assert llm._lane_params(s, "quality") == (s.llm_model, s.llm_base_url, "quality-key")


def test_lane_for_mode_routing_table() -> None:
    assert llm.lane_for_mode("speed") == "instant"
    assert llm.lane_for_mode("balanced") == "quality"
    assert llm.lane_for_mode("quality") == "quality"


def test_lane_context_overrides_dspy_lm(monkeypatch: pytest.MonkeyPatch) -> None:
    s = _settings(cerebras_api_key="csk-test")
    monkeypatch.setattr(llm, "get_settings", lambda: s)
    monkeypatch.setattr(llm, "_fake_installed", False)
    llm.configure_dspy(s)
    with llm.lane_context("instant"):
        assert "zai-glm-4.7" in dspy.settings.lm.model
    assert "zai-glm-4.7" not in dspy.settings.lm.model  # restored after scope


def test_lane_context_noop_when_unconfigured(monkeypatch: pytest.MonkeyPatch) -> None:
    s = _settings()
    monkeypatch.setattr(llm, "get_settings", lambda: s)
    monkeypatch.setattr(llm, "_fake_installed", False)
    llm.configure_dspy(s)
    with llm.lane_context("instant"):
        assert s.llm_model in dspy.settings.lm.model


def test_fake_seam_wins_over_lanes(monkeypatch: pytest.MonkeyPatch) -> None:
    s = _settings(cerebras_api_key="csk-test")
    monkeypatch.setattr(llm, "get_settings", lambda: s)
    llm.configure_fake_dspy({"answer": "stub"})
    fake = dspy.settings.lm
    with llm.lane_context("instant"):
        assert dspy.settings.lm is fake  # the fake serves every lane


def test_forward_in_lane_returns_result(monkeypatch: pytest.MonkeyPatch) -> None:
    s = _settings(cerebras_api_key="csk-test")
    monkeypatch.setattr(llm, "get_settings", lambda: s)
    monkeypatch.setattr(llm, "_fake_installed", False)
    llm.configure_dspy(s)
    seen: list[str] = []

    def probe(arg: str) -> str:
        seen.append(dspy.settings.lm.model)
        return arg

    assert llm.forward_in_lane("instant", probe, "ok") == "ok"
    assert seen and "zai-glm-4.7" in seen[0]


def test_chat_model_lane_selection(monkeypatch: pytest.MonkeyPatch) -> None:
    s = _settings(cerebras_api_key="csk-test")
    monkeypatch.setattr(llm, "get_settings", lambda: s)
    assert llm.chat_model(lane="instant").model_name == "zai-glm-4.7"
    assert llm.chat_model().model_name == s.llm_model
