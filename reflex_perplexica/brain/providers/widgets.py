"""Live query widgets behind one interface — weather, stock, calculation.

All keyless: Open-Meteo (weather), Stooq CSV (stock), in-process safe arithmetic
(calculation, via an AST evaluator — never `eval`). Any failure returns None so the
answer degrades to omission and never blocks on a widget.
"""

from __future__ import annotations

import ast
import operator
import re
from collections.abc import Callable
from decimal import Decimal
from typing import Any

import httpx

from reflex_perplexica.models.blocks import WidgetBlock, WidgetKind

_GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
_FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
_STOOQ_URL = "https://stooq.com/q/l/"

_WEATHER_STOPWORDS = {
    "weather",
    "forecast",
    "temperature",
    "in",
    "for",
    "the",
    "tomorrow",
    "today",
    "this",
    "week",
    "will",
    "it",
    "rain",
    "be",
}
_BIN_OPS: dict[type[ast.operator], Callable[[Any, Any], Any]] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
_UNARY_OPS: dict[type[ast.unaryop], Callable[[Any], Any]] = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


async def fetch_widget(
    kind: WidgetKind, query: str, *, client: httpx.AsyncClient | None = None
) -> WidgetBlock | None:
    """Fetch a widget for the query, or None on any failure (never raises)."""
    try:
        if kind is WidgetKind.calculation:
            return _calculation(query)
        if kind is WidgetKind.weather:
            return await _weather(query, client)
        if kind is WidgetKind.stock:
            return await _stock(query, client)
    except Exception:
        return None
    return None


# ── calculation (safe AST evaluator) ─────────────────────────────────────────
def _safe_eval(expr: str) -> Decimal:
    node = ast.parse(expr, mode="eval").body
    return _eval_node(node)


def _eval_node(node: ast.AST) -> Decimal:
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return Decimal(str(node.value))
    if isinstance(node, ast.BinOp) and type(node.op) in _BIN_OPS:
        return Decimal(_BIN_OPS[type(node.op)](_eval_node(node.left), _eval_node(node.right)))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPS:
        return Decimal(_UNARY_OPS[type(node.op)](_eval_node(node.operand)))
    raise ValueError("unsupported expression")


def _calculation(query: str) -> WidgetBlock | None:
    cleaned = query.replace("^", "**").replace("×", "*").replace("÷", "/")  # noqa: RUF001
    match = re.search(r"[-+*/%(). \d]*\d[-+*/%(). \d]*", cleaned)
    if not match:
        return None
    expr = match.group().strip()
    if not any(op in expr for op in "+-*/%") and "**" not in expr:
        return None
    result = _safe_eval(expr)
    return WidgetBlock(
        kind=WidgetKind.calculation,
        title="Calculation",
        data={"expression": expr, "result": str(result.normalize())},
    )


# ── weather (Open-Meteo, keyless) ────────────────────────────────────────────
def _location_from(query: str) -> str:
    words = [w for w in re.findall(r"[A-Za-z]+", query) if w.lower() not in _WEATHER_STOPWORDS]
    return " ".join(words).strip() or query


async def _weather(query: str, client: httpx.AsyncClient | None) -> WidgetBlock | None:
    owns = client is None
    http = client or httpx.AsyncClient(timeout=10.0)
    try:
        place = _location_from(query)
        geo = (await http.get(_GEOCODE_URL, params={"name": place, "count": 1})).json()
        results = geo.get("results") or []
        if not results:
            return None
        loc = results[0]
        fc = (
            await http.get(
                _FORECAST_URL,
                params={
                    "latitude": loc["latitude"],
                    "longitude": loc["longitude"],
                    "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max",
                    "forecast_days": 3,
                    "timezone": "auto",
                },
            )
        ).json()
        daily = fc.get("daily", {})
        days = [
            {
                "date": d,
                "high": hi,
                "low": lo,
                "precip_pct": pp,
            }
            for d, hi, lo, pp in zip(
                daily.get("time", []),
                daily.get("temperature_2m_max", []),
                daily.get("temperature_2m_min", []),
                daily.get("precipitation_probability_max", []),
                strict=False,
            )
        ]
        if not days:
            return None
        return WidgetBlock(
            kind=WidgetKind.weather,
            title=f"Weather · {loc.get('name', place)}",
            data={"location": loc.get("name", place), "unit": "°C", "days": days},
        )
    finally:
        if owns:
            await http.aclose()


# ── stock (Stooq CSV, keyless) ───────────────────────────────────────────────
def _ticker_from(query: str) -> str:
    tokens = re.findall(r"[A-Za-z.]{1,6}", query)
    ignore = {"stock", "price", "quote", "share", "for", "the", "of", "what", "is"}
    for tok in tokens:
        if tok.lower() not in ignore:
            return str(tok).upper()
    return ""


async def _stock(query: str, client: httpx.AsyncClient | None) -> WidgetBlock | None:
    ticker = _ticker_from(query)
    if not ticker:
        return None
    owns = client is None
    http = client or httpx.AsyncClient(timeout=10.0)
    try:
        # Stooq wants a market suffix for US equities; try the bare and `.us` forms.
        for symbol in (ticker.lower(), f"{ticker.lower()}.us"):
            resp = await http.get(
                _STOOQ_URL, params={"s": symbol, "f": "sd2t2ohlcv", "h": "", "e": "csv"}
            )
            resp.raise_for_status()
            lines = resp.text.strip().splitlines()
            if len(lines) < 2:
                continue
            header = lines[0].split(",")
            row = lines[1].split(",")
            record = dict(zip(header, row, strict=False))
            close = record.get("Close", "N/D")
            if close in ("N/D", ""):
                continue
            return WidgetBlock(
                kind=WidgetKind.stock,
                title=f"{ticker} · {record.get('Close')}",
                data={
                    "ticker": ticker,
                    "date": record.get("Date", ""),
                    "open": record.get("Open", ""),
                    "high": record.get("High", ""),
                    "low": record.get("Low", ""),
                    "close": close,
                    "volume": record.get("Volume", ""),
                },
            )
        return None
    finally:
        if owns:
            await http.aclose()
