"""Access-gate token logic + guards (D1)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pytest

from reflex_perplexica.states import auth as auth_mod
from reflex_perplexica.states.auth import AuthState, derive_token, password_matches


@dataclass
class _FakeSettings:
    gate_password: str

    @property
    def gate_enabled(self) -> bool:
        return bool(self.gate_password)


def _use_settings(monkeypatch: pytest.MonkeyPatch, password: str) -> None:
    monkeypatch.setattr(auth_mod, "get_settings", lambda: _FakeSettings(password))


def _state(**fields: Any) -> AuthState:
    s = AuthState(_reflex_internal_init=True)
    for k, v in fields.items():
        setattr(s, k, v)
    return s


# ── token primitives ─────────────────────────────────────────────────────────
def test_password_matches_is_true_only_for_the_secret() -> None:
    assert password_matches("hunter2", "hunter2") is True
    assert password_matches("wrong", "hunter2") is False


def test_derive_token_is_deterministic_and_password_bound() -> None:
    assert derive_token("a") == derive_token("a")
    assert derive_token("a") != derive_token("b")


# ── verified computed var ─────────────────────────────────────────────────────
def test_verified_true_when_gate_disabled(monkeypatch: pytest.MonkeyPatch) -> None:
    _use_settings(monkeypatch, "")
    assert _state(token="anything").verified is True


def test_verified_true_with_matching_token(monkeypatch: pytest.MonkeyPatch) -> None:
    _use_settings(monkeypatch, "hunter2")
    assert _state(token=derive_token("hunter2")).verified is True


def test_verified_false_without_token(monkeypatch: pytest.MonkeyPatch) -> None:
    _use_settings(monkeypatch, "hunter2")
    assert _state(token="").verified is False


def test_stale_token_after_rotation_fails_closed(monkeypatch: pytest.MonkeyPatch) -> None:
    old_cookie = derive_token("old-password")
    _use_settings(monkeypatch, "new-password")  # password rotated
    assert _state(token=old_cookie).verified is False


# ── guards ────────────────────────────────────────────────────────────────────
def test_require_gate_passes_when_verified(monkeypatch: pytest.MonkeyPatch) -> None:
    _use_settings(monkeypatch, "")  # disabled ⇒ verified
    assert _state().require_gate() is None


def test_require_gate_redirects_when_unverified(monkeypatch: pytest.MonkeyPatch) -> None:
    _use_settings(monkeypatch, "hunter2")
    assert _state(token="").require_gate() is not None  # redirect EventSpec


# ── submit flow ───────────────────────────────────────────────────────────────
async def _drive(gen: Any) -> list[Any]:
    return [ev async for ev in gen]


@pytest.mark.asyncio
async def test_submit_correct_password_sets_token_and_redirects(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _use_settings(monkeypatch, "hunter2")

    async def _no_sleep(_seconds: float) -> None:
        return None

    monkeypatch.setattr(auth_mod.asyncio, "sleep", _no_sleep)
    s = _state()

    events = await _drive(AuthState.submit.fn(s, {"password": "hunter2"}))

    assert s.token == derive_token("hunter2")
    assert s.error == ""
    assert s.exiting is True
    assert any(ev is not None for ev in events)  # a redirect was yielded


@pytest.mark.asyncio
async def test_submit_wrong_password_shakes_and_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    _use_settings(monkeypatch, "hunter2")

    async def _no_sleep(_seconds: float) -> None:
        return None

    monkeypatch.setattr(auth_mod.asyncio, "sleep", _no_sleep)
    s = _state()

    await _drive(AuthState.submit.fn(s, {"password": "nope"}))

    assert s.token == ""  # no session minted
    assert s.error == "Incorrect password."
    assert s.shaking is False  # reset after the shake window
