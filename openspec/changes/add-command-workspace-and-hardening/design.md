# Design — Command Workspace and Hardening

## 1. Two-lane LLM routing

**Decision: one OpenAI-compatible client factory, two configured lanes, call-site routing.**

Cerebras exposes an OpenAI-compatible endpoint (`https://api.cerebras.ai/v1`), so no new SDK.
`config.py` gains an optional instant-lane block (`CEREBRAS_API_KEY`, `INSTANT_MODEL`
default `zai-glm-4.7`, base URL default Cerebras). `brain/llm.py` grows
`get_chat_model(lane)` / `configure_dspy(lane)` where `lane ∈ {instant, quality}`:

- `instant` → Cerebras when configured, else silently the quality lane (graceful
  degradation is a config check, not an exception path — a missing key must never
  break a request).
- Routing table (call-site, not middleware — 3 sites, a registry would be ceremony):
  - classification → instant
  - follow-up suggestions → instant
  - synthesis → instant when `mode == "speed"`, quality otherwise
- Runtime failure of the instant lane inside an activity is already covered by
  Temporal retry policies; after retries exhaust, the classify fallback default
  applies as today. No bespoke circuit breaker.

`zai-glm-4.7` is chosen because it is the same model family as the quality lane
(GLM-5.1), so the compiled DSPy programs transfer without recompilation.

## 2. Command workspace

**Decision: lean custom palette in the design system, no `cmdk` dependency.**

A filter-as-you-type list with keyboard navigation is ~150 LOC with the existing
Carbon/CVA primitives; `cmdk` would add a dependency for behavior we can own and
style exactly. Component contract:

- `CommandPalette({ open, commands, recentChats, onSelect, onClose })` — controlled;
  Reflex state owns `open` and the command registry (static commands + recent chats
  from `chats_repo`).
- ARIA: `role="dialog"` + `aria-modal`, input as `combobox`, results `listbox`,
  arrow/Enter/Escape handling, focus trapped and restored on close.
- Global ⌘K/Ctrl-K listener registered next to the existing `/` shortcut in
  `reflex_perplexica.py` head script; dispatches to a new `ShellState.toggle_palette`.
- Command execution = existing event handlers (`rx.redirect`, theme toggle,
  `SettingsState` mode setter) — the palette adds no new business logic.

## 3. PWA native polish

- Icons: generate 192/512 PNG + 512 maskable from a simple scripted SVG (checked in),
  plus `apple-touch-icon`; reference all in the manifest.
- Service worker v2: versioned cache names; precache app shell on install;
  stale-while-revalidate for `/_next`-style static assets; network-first with
  offline fallback for navigations; `skipWaiting`/`clientsClaim` so updates apply
  on next load without a stuck tab.
- `viewport-fit=cover` + safe-area padding on the shell.

## 4. Observability

`reflex_perplexica/observability/tracing.py` with a single `traced(name, run_id)`
context manager + `init_tracing()` called from worker and web entrypoints.
LangSmith via `LANGCHAIN_TRACING_V2` env wiring; Langfuse via its SDK client.
Both strictly optional: init failures and emit failures log at WARNING and never
propagate (the observability spec's degradation requirement). Spans tagged with
`workflow_id`/`run_id` so both backends correlate one query into one trace tree.

## 5. PDF export

`fpdf2` (pure-Python, no system deps) renders the answer turn (query heading,
answer text, numbered sources) server-side; `rx.download` serves real bytes.
Replaces the `.txt` stand-in.

## 6. Deploy

Multi-stage Dockerfile (node build of design system → uv-installed Python runtime;
one image, `web`/`worker` commands). `deploy/docker-compose.yml`: caddy, web,
worker, surrealdb, temporal, temporal-postgres, searxng — named volumes, memory
limits. `Caddyfile` auto-TLS on `$APP_DOMAIN`. `deploy/scripts/provision.sh`
idempotent via `hcloud` using `HETZNER_PERPLEXICA_KEY` from env (never committed).
This change ships and verifies the artifacts (compose config validates, image
builds); actually provisioning a server is an operator action, not a task gate.

## 7. Release engineering

semantic-release with the default commit-analyzer/release-notes/changelog/git/github
plugin chain in `.releaserc.json`; GitHub Actions: `ci.yml` runs the full check
pipeline (pnpm check → oxlint + tsc + vitest; uv run ruff + mypy + pytest) on every
push/PR, `release.yml` runs semantic-release on green main. Conventional commits
are the contract from this change forward.

## 8. E2E

Playwright (TS, in `tests/e2e/`) against `reflex run` with the fake-LLM backend env
already used by integration tests. Lean suite: navigation, home→cited answer,
citation click opens source panel, library lifecycle, ⌘K palette. Two widths
(375, 1280) — the four-width sweep stays in the responsive audit, not e2e.
