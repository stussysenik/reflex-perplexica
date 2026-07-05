# Tasks — add-command-workspace-and-hardening

## 1. Instant lane (Cerebras two-lane routing)

- [x] 1.1 Add instant-lane settings to `config.py` (`CEREBRAS_API_KEY`, `INSTANT_MODEL` default `zai-glm-4.7`, `INSTANT_BASE_URL` default `https://api.cerebras.ai/v1`, `instant_enabled` property); unit tests for enabled/disabled resolution
- [x] 1.2 Extend `brain/llm.py` with lane-aware `get_chat_model(lane)` / `configure_dspy(lane)`; instant lane silently resolves to quality when unconfigured; unit tests for routing table and fallback
- [x] 1.3 Route call sites: classification → instant, suggestions → instant, synthesis → instant iff mode == speed (in `workflows/activities.py` / `brain/programs`); tests assert lane per call site
- [x] 1.4 Live smoke: one speed-mode query end-to-end against real Cerebras returns a cited answer

## 2. Command workspace

- [x] 2.1 Build `CommandPalette.tsx` in `packages/design-system` (controlled, filter, Arrow/Enter/Escape, dialog+combobox+listbox ARIA, focus trap/restore); vitest for filtering and keyboard semantics; oxlint + tsc clean
- [x] 2.2 Bind in `design_system.py`; add `ShellState` palette state (open flag, static commands + recent chats from `chats_repo`) and ⌘K/Ctrl-K global listener; commands execute via existing handlers (redirect, theme toggle, default-mode setter)
- [ ] 2.3 Mount the palette in the app shell on all pages; verify open→filter→execute→close and focus restoration in the browser

## 3. PWA native polish

- [ ] 3.1 Generate and check in icon set (192, 512, 512-maskable PNG + apple-touch-icon) from a scripted SVG; reference in `manifest.webmanifest` and head links
- [ ] 3.2 Service worker v2: versioned caches, precached shell, stale-while-revalidate static assets, network-first navigations with offline fallback, skipWaiting/clientsClaim
- [ ] 3.3 Add `viewport-fit=cover` + safe-area insets on the shell; verify installability (manifest + SW pass devtools audit) and offline shell load

## 4. Discover wiring

- [x] 4.1 Implement `DiscoverState`: prompt-card click creates a chat via the existing search submit path and redirects to `/c/{chat_id}`; browser-verify one card end-to-end

## 5. Observability

- [x] 5.1 Implement `observability/tracing.py` (init + traced spans, LangSmith env wiring, Langfuse client, workflow/run-id tags); wire into worker and web entrypoints and LLM/tool call sites
- [x] 5.2 Degradation test: with Langfuse unreachable, a query completes and the failure is only logged (unit/integration)

## 6. PDF export

- [x] 6.1 Add `fpdf2`; render query + answer + numbered sources to real PDF bytes in `handle_export_pdf`; unit test asserts a parseable PDF

## 7. Deploy artifacts

- [x] 7.1 Write multi-stage `deploy/Dockerfile` (design-system build → uv runtime; one image, web/worker commands) and production `deploy/docker-compose.yml` (caddy, web, worker, surrealdb, temporal, temporal-postgres, searxng; named volumes, memory limits); `docker compose config` validates
- [x] 7.2 Write `deploy/Caddyfile` (auto-TLS `$APP_DOMAIN`) and idempotent `deploy/scripts/provision.sh` (hcloud: server + firewall 22/80/443, token from env only); shellcheck clean, no secrets in repo

## 8. E2E (Playwright)

- [ ] 8.1 Set up Playwright in `tests/e2e` against `reflex run` with the fake-LLM backend; specs: navigation, home → cited answer, citation → sources panel, library lifecycle, command palette; green at 375 and 1280 widths

## 9. Release engineering

- [ ] 9.1 Add `.releaserc.json` (commit-analyzer → notes → changelog → git → github) and `.github/workflows/ci.yml` + `release.yml` (full JS+Python check pipeline gates release on main)
- [ ] 9.2 Adopt conventional commits: land this change as conventional commits; verify semantic-release dry-run computes the expected next version

## 10. Validation & archive

- [ ] 10.1 Full gate to zero: `pnpm check` (oxlint, tsc, vitest) + ruff + mypy + pytest (unit + integration) + Playwright suite
- [ ] 10.2 `openspec validate add-command-workspace-and-hardening --strict`; sync spec deltas and archive the change
