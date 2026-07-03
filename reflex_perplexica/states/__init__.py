"""Reflex state, one module per product surface.

Replaces the former monolithic `state.py`. Reflex owns app state; the
design-system XState machines own only widget-local interaction state (per the
bootstrap D2 boundary). Pages import the specific state class they need from
`reflex_perplexica.states.<surface>`.
"""

from __future__ import annotations

from reflex_perplexica.states.search import MODES, SearchState
from reflex_perplexica.states.shell import UIState

__all__ = ["MODES", "SearchState", "UIState"]
