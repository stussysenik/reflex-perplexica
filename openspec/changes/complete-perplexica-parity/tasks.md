## 1. Foundation: config, toolchain, dev services

- [x] 1.1 Add Python deps to `pyproject.toml` (temporalio, dspy, langgraph, langchain, langfuse, langsmith, surrealdb, pydantic-settings, pypdf, python-docx, pytest, pytest-asyncio) with ruff + mypy config; `uv sync` clean
- [x] 1.2 Write `deploy/docker-compose.dev.yml` (pinned surrealdb, temporal + temporal-postgres + temporal-ui, searxng with `deploy/searxng/settings.yml`); `docker compose up -d` healthy
- [x] 1.3 Implement `config.py` (pydantic-settings, fail-fast on missing required env) and rewrite `.env.example` to the D8/D13 contract (LLM, SurrealDB, Temporal, SearxNG, LangSmith/Langfuse, APP_DOMAIN; Hetzner tokens documented as `.env.local`-only)
- [x] 1.4 Split `state.py` into `states/` (shell, search, chat, library, settings, discover, uploads) with pages importing from `states.*`; fix the balanced=6 budget comment; app still renders
- [x] 1.5 Root `check` script runs oxlint + tsc + vitest + ruff + mypy + pytest to zero on the current tree

## 2. Research record (SurrealDB)

- [x] 2.1 Author `db/schema.surql`: SCHEMAFULL `chat`, `message`, `upload`, `upload_chunk` (1024-dim HNSW cosine index), `shared_link`, `mode_config` (seeded speed 2/7000, balanced 6/16000, quality 25/35000)
- [x] 2.2 Implement `db/client.py` (async SDK, idempotent schema apply on startup) and Pydantic `models/` (blocks, record, classify) with validation unit tests
- [x] 2.3 Implement `db/repos/` (chats, uploads, shares, modes) returning Pydantic models; integration tests against dev SurrealDB cover CRUD, lifecycle timestamps, and KNN chunk search
- [x] 2.4 Implement the 30-day trash purge job and library lifecycle transitions (bookmark/archive/trash/restore/purge); integration-test purge of an expired chat
- [x] 2.5 Implement JSON export/import of a chat; round-trip test renders identical blocks

## 3. AI brain (DSPy + LangGraph + providers)

- [x] 3.1 Implement `brain/llm.py` (LangChain chat + embedding clients from Settings) and a deterministic fake LLM honoring DSPy signatures for tests
- [x] 3.2 Implement DSPy programs with signatures — classifier (skip-search/source-hints/widget-flags/standalone reformulation), planner, synthesizer, suggester — seed few-shot examples, compile, and check in artifacts under `brain/programs/compiled/`
- [x] 3.3 Implement `brain/providers/searxng.py` (web/academic/discussion variants, typed deduped results) and `scrape.py`; unit tests on recorded fixtures
- [x] 3.4 Build the LangGraph synthesis graph (plan → gather → draft → cite → verify) emitting typed blocks with `[n]` citations; unit-test that cite attaches sources and invalid blocks are rejected
- [x] 3.5 Implement `brain/providers/widgets.py` (Open-Meteo, Stooq, safe in-process calculation) behind one interface; unit tests including failure-degrades-to-omission

## 4. Durable orchestration (Temporal)

- [x] 4.1 Implement `workflows/activities.py` (classify, searches, scrape, uploads_search, synthesize, persist) with retry/timeout policies and safe-default classification fallback
- [x] 4.2 Implement `workflows/research.py`: planner loop with parallel actions, `done` termination, hard iteration caps + soft ms budgets read from `mode_config`, uploads_search gated on attachments
- [x] 4.3 Implement `workflows/worker.py` entrypoint and the stream-event query protocol (typed events with step + elapsed_ms); a scripted query returns streamed blocks end-to-end from the CLI
- [x] 4.4 Durability red/green: integration test SIGKILLs the worker mid-quality-run, restarts it, and asserts the workflow resumes and completes with prior results intact

## 5. Design-system parity components

- [ ] 5.1 Build CitedText (interactive `[n]` markers), SourceCard, and ProgressTimeline in `packages/design-system` with CVA variants; typecheck + vitest pass
- [ ] 5.2 Build ActionBar (copy variants/share/bookmark/export MD+PDF/TTS), SuggestionChips, WidgetCard, FileUploader, ModeSelector; extend machine tests (upload gating, streaming phases)
- [ ] 5.3 Bind all new components in `design_system.py` and smoke-render each through a Reflex page in the browser

## 6. Chat surface and streaming UX

- [ ] 6.1 Create `/c/[chat_id]` page + chat state: home submit creates the chat, redirects, and a background task polls the workflow query, applying events through the streamingAnswer machine
- [ ] 6.2 Render the block stream: incremental text with citations, sources panel (citation click opens/scrolls/highlights), research substeps, live ETA vs mode budget, stage-attributed failure card with retry
- [ ] 6.3 Wire ActionBar to real behavior: copy variants, share → `/s/{slug}`, bookmark, Markdown + PDF export, TTS; suggestions submit as the next query
- [ ] 6.4 Permalink reload renders the persisted record identically (verified against the streamed session)

## 7. Uploads end-to-end

- [ ] 7.1 Implement ingestion (PDF/DOCX/TXT parse → ~1000-char chunks → embeddings → SurrealDB) with unsupported-type rejection; integration test
- [ ] 7.2 Wire FileUploader into the composer with machine-driven states; attached files visibly associate to the chat and gate research until ready
- [ ] 7.3 Register `uploads_search` in the action registry (attachment-gated); verify an uploaded PDF's content is cited in an answer

## 8. Library, Discover, Settings, Shared pages

- [ ] 8.1 Wire Library to repos: four tabs, recency order, row actions, trash countdown, purge confirmation; reopen navigates to `/c/{chat_id}`
- [ ] 8.2 Wire Discover prompt cards to start new chats; wire Settings (theme, persisted default mode, per-mode iteration/budget editing with reset-to-default taking effect without restart)
- [ ] 8.3 Implement `/s/[slug]` read-only shared page rendering query, answer, and sources without a session

## 9. Shell, PWA, accessibility

- [ ] 9.1 Add `manifest.webmanifest` + icons + service worker (offline app shell); installable over HTTPS
- [ ] 9.2 Keyboard pass: `/` focuses composer, Enter/Shift+Enter, full keyboard operability with visible focus order; screen-reader labels on all controls
- [ ] 9.3 Verify 320/768/1024/1440 no-overflow, safe-area insets, `prefers-reduced-motion` suppression; Lighthouse accessibility 100 + installable

## 10. Observability

- [ ] 10.1 Implement `observability/tracing.py`: LangSmith + Langfuse across all LLM/tool calls, spans tagged with workflow/run id; one query yields correlated trace trees in both backends
- [ ] 10.2 Verify graceful degradation: with Langfuse unreachable, the query completes and the failure is only logged

## 11. End-to-end tests

- [ ] 11.1 Playwright: primary navigation, search-to-cited-answer (fake-LLM backend), citation interaction, and library lifecycle flows at the four canonical widths

## 12. Deploy to Hetzner

- [ ] 12.1 Write `deploy/Dockerfile` (multi-stage, one image / web + worker commands) and `deploy/docker-compose.yml` (caddy, web, worker, surrealdb, temporal, temporal-postgres, searxng, optional langfuse profile) with named volumes and per-service memory limits
- [ ] 12.2 Write `Caddyfile` (auto-TLS for `$APP_DOMAIN`) and `deploy/scripts/provision.sh` (idempotent hcloud via `HETZNER_PERPLEXICA_KEY`: server, firewall 22/80/443); confirm no token reaches repo or image
- [ ] 12.3 Provision, point DNS, populate `/opt/reflex-perplexica/.env`, `docker compose up -d`; smoke-test one research query over HTTPS with traces visible in both backends
- [ ] 12.4 Document and verify backup/restore (SurrealDB export → fresh volume renders the same Library) and confirm data survives a redeploy

## 13. Validation & handoff

- [ ] 13.1 Full gate to zero: `pnpm check` (oxlint, tsc, vitest) + ruff + mypy + pytest including integration suite
- [ ] 13.2 `openspec validate complete-perplexica-parity --strict`; sync/archive this change and archive `bootstrap-reflex-perplexica` as superseded (no spec sync)
