# Add Command Workspace and Hardening

## Why

The Perplexica parity rebuild is functionally complete (chat streaming, uploads, library, settings, shared links, design system), but it does not yet feel like a native, instantaneous product: every LLM call routes through the single quality model, Discover is a stub, there is no command surface, and the ship story — observability, production deploy, e2e coverage, releases — is unbuilt. This change finishes the planned scope so the app is a portfolio-grade, installable PWA that responds instantly.

## What Changes

- **Two-lane LLM routing**: add a Cerebras-hosted instant lane (`zai-glm-4.7`) for latency-critical calls — query classification, follow-up suggestions, speed-mode synthesis — while balanced/quality synthesis stays on the existing quality lane (GLM-5.1 on Modal). Instant lane degrades gracefully to the quality lane when unconfigured or unavailable.
- **Command workspace**: a ⌘K/Ctrl-K command palette — new chat, navigate (Home/Library/Discover/Settings), jump to recent chats, switch default mode, toggle theme — keyboard-first and fully accessible.
- **PWA native polish**: proper icon set (192/512 + maskable + apple-touch), upgraded service-worker caching (precached shell, stale-while-revalidate assets, offline fallback), safe-area insets. Implements the existing `design-system` PWA requirement fully.
- **Discover wiring**: prompt cards dispatch real chats (implements existing `product-surface` requirement).
- **Observability**: implement `observability/tracing.py` — LangSmith + Langfuse spans across LLM/tool calls, correlated by workflow run id, graceful degradation (existing `observability` spec, currently unmet).
- **Production deploy artifacts**: multi-stage Dockerfile, production docker-compose, Caddyfile, idempotent Hetzner provision script (existing `self-host-hetzner` spec, currently unmet).
- **Playwright e2e suite** for the core flows (home → cited answer with fake LLM backend, citation interaction, library lifecycle, command palette).
- **Real PDF export**: replace the `.txt` stand-in in the action bar with an actual PDF.
- **Release engineering**: semantic-release driven by conventional commits + CI quality gates (full JS/TS + Python check pipeline).

## Capabilities

### New Capabilities

- `command-workspace`: global command palette — open/close semantics, command set, keyboard-first accessibility.
- `release-engineering`: automated semantic versioning from conventional commits and CI quality gates.

### Modified Capabilities

- `answer-synthesis`: adds a two-lane model routing requirement (instant lane for classification/suggestions/speed-mode, quality lane for balanced/quality synthesis, graceful fallback).

## Impact

- `reflex_perplexica/brain/llm.py`, `brain/programs/*`, `config.py` — lane configuration and routing.
- `reflex_perplexica/observability/` (new), `workflows/activities.py` — tracing.
- `packages/design-system` — new CommandPalette component; `design_system.py` binding.
- `reflex_perplexica/states/*`, `components/shell.py`, `pages/*` — palette state, Discover dispatch, PDF export.
- `assets/` — icons, manifest, service worker.
- `deploy/` — Dockerfile, compose, Caddyfile, provision script.
- Root `package.json`, `.github/workflows/`, `pyproject.toml` — semantic-release, CI, fpdf2 + playwright deps.
