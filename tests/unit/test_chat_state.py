"""ChatState turn identity + stop/regenerate guards (D5, D6).

Reflex wraps event methods in an ``EventHandler``; the raw coroutine is reached
via ``.fn`` so the guards can be exercised without a live Temporal/DB stack.
"""

from __future__ import annotations

from typing import Any

import pytest

from reflex_perplexica.states import chat as chat_mod
from reflex_perplexica.states.chat import ChatState, turn_workflow_id


def _fn(name: str):  # type: ignore[no-untyped-def]
    """The undecorated coroutine behind an rx.event handler."""
    return ChatState.__dict__[name].fn


def _state(**fields: Any) -> ChatState:
    s = ChatState(_reflex_internal_init=True)
    for k, v in fields.items():
        setattr(s, k, v)
    return s


# ── 1.1 per-turn workflow identity ───────────────────────────────────────────
def test_sequential_turns_get_distinct_ids() -> None:
    first = turn_workflow_id("chatA", "msg1", 0)
    second = turn_workflow_id("chatA", "msg2", 0)
    assert first != second
    assert first == "research-chatA-msg1-a0"


def test_regeneration_bumps_only_the_attempt_suffix() -> None:
    base = turn_workflow_id("chatA", "msg1", 0)
    regen = turn_workflow_id("chatA", "msg1", 1)
    assert base == "research-chatA-msg1-a0"
    assert regen == "research-chatA-msg1-a1"
    assert base.rsplit("-a", 1)[0] == regen.rsplit("-a", 1)[0]


# ── 1.4 regenerate guard + path ───────────────────────────────────────────────
@pytest.mark.asyncio
async def test_regenerate_is_noop_while_streaming(monkeypatch: pytest.MonkeyPatch) -> None:
    async def _boom(_chat_id: str) -> None:
        raise AssertionError("must not delete while streaming")

    monkeypatch.setattr(chat_mod.chats_repo, "remove_last_assistant_message", _boom)
    s = _state(streaming=True, attempt=2, active_chat_id="c1")

    result = await _fn("regenerate")(s)

    assert result is None
    assert s.attempt == 2


@pytest.mark.asyncio
async def test_regenerate_removes_answer_and_bumps_attempt(monkeypatch: pytest.MonkeyPatch) -> None:
    removed: list[str] = []

    async def _remove(chat_id: str) -> None:
        removed.append(chat_id)

    async def _get_chat(_chat_id: str) -> None:
        return None  # skip the reload branch; guard/attempt logic is what we assert

    monkeypatch.setattr(chat_mod.chats_repo, "remove_last_assistant_message", _remove)
    monkeypatch.setattr(chat_mod.chats_repo, "get_chat", _get_chat)
    s = _state(streaming=False, attempt=0, active_chat_id="c1")

    result = await _fn("regenerate")(s)

    assert removed == ["c1"]
    assert s.attempt == 1
    assert result is not None  # re-enters poll_workflow


# ── 1.4 stop_generation guard + path ─────────────────────────────────────────
@pytest.mark.asyncio
async def test_stop_generation_is_noop_when_not_streaming(monkeypatch: pytest.MonkeyPatch) -> None:
    import reflex_perplexica.workflows.worker as worker_mod

    async def _boom() -> None:
        raise AssertionError("must not connect when idle")

    monkeypatch.setattr(worker_mod, "connect", _boom)
    s = _state(streaming=False, _active_workflow_id="research-c1-m1-a0")

    await _fn("stop_generation")(s)

    assert s.streaming is False


@pytest.mark.asyncio
async def test_stop_generation_signals_and_clears_streaming(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import reflex_perplexica.workflows.worker as worker_mod

    signalled: list[Any] = []

    class _Handle:
        async def signal(self, sig: Any) -> None:
            signalled.append(sig)

    class _Client:
        def get_workflow_handle(self, wid: str) -> _Handle:
            assert wid == "research-c1-m1-a0"
            return _Handle()

    async def _connect() -> _Client:
        return _Client()

    monkeypatch.setattr(worker_mod, "connect", _connect)
    s = _state(streaming=True, _active_workflow_id="research-c1-m1-a0")

    await _fn("stop_generation")(s)

    assert len(signalled) == 1
    assert s.streaming is False
    assert s.current_step_label == "Stopping…"
