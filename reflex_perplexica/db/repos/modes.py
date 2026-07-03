"""Mode-config repository — per-mode research budgets, runtime-editable."""

from __future__ import annotations

from typing import Any

from surrealdb import RecordID

from reflex_perplexica.db.client import get_db
from reflex_perplexica.db.repos._common import one, rows
from reflex_perplexica.models.record import DEFAULT_MODE_CONFIGS, ModeConfig

_VALID = set(DEFAULT_MODE_CONFIGS)


def _row_to_mode(mode: str, row: dict[str, Any] | None) -> ModeConfig:
    if row is None:
        return DEFAULT_MODE_CONFIGS[mode]
    return ModeConfig(
        mode=mode,
        max_iterations=int(row.get("max_iterations", DEFAULT_MODE_CONFIGS[mode].max_iterations)),
        time_budget_ms=int(row.get("time_budget_ms", DEFAULT_MODE_CONFIGS[mode].time_budget_ms)),
    )


async def get_mode(mode: str) -> ModeConfig:
    if mode not in _VALID:
        mode = "balanced"
    db = await get_db()
    row = one(await db.query("SELECT * FROM $m", {"m": RecordID("mode_config", mode)}))
    return _row_to_mode(mode, row)


async def all_modes() -> list[ModeConfig]:
    db = await get_db()
    by_id = {
        str(getattr(r.get("id"), "id", "")): r
        for r in rows(await db.query("SELECT * FROM mode_config"))
    }
    return [_row_to_mode(m, by_id.get(m)) for m in ("speed", "balanced", "quality")]


async def update_mode(mode: str, *, max_iterations: int, time_budget_ms: int) -> ModeConfig:
    if mode not in _VALID:
        raise ValueError(f"unknown mode: {mode}")
    db = await get_db()
    await db.query(
        "UPDATE $m SET max_iterations = $i, time_budget_ms = $b",
        {"m": RecordID("mode_config", mode), "i": max_iterations, "b": time_budget_ms},
    )
    return ModeConfig(mode=mode, max_iterations=max_iterations, time_budget_ms=time_budget_ms)


async def reset_mode(mode: str) -> ModeConfig:
    default = DEFAULT_MODE_CONFIGS[mode]
    return await update_mode(
        mode, max_iterations=default.max_iterations, time_budget_ms=default.time_budget_ms
    )
