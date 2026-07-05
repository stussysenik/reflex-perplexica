## 1. Workspace & toolchain

- [x] 1.1 Create polyglot workspace: `pnpm-workspace.yaml` (`apps/*`, `packages/*`), root `package.json`, `pyproject.toml` (uv) for the Python app, `.gitignore`, and `git init`
- [ ] 1.2 Add `.env.example` documenting every secret (LLM provider, SearxNG, Postgres, LangSmith, Langfuse, domain) and load via Pydantic `BaseSettings`
- [ ] 1.3 Add tooling gates: `oxlint` + `.oxlintrc.json` and strict `tsc` for TS packages; `ruff` + `ruff format` + `mypy` for Python; root `check` script
- [x] 1.4 Scaffold Reflex app (`reflex init`) at repo root (single Python project; `brain/` + `workflows/` subpackages, worker as a second entrypoint); confirm dev server serves a blank page

## 2. Design system (Carbon + CVA + XState, Reflex-wrapped)

- [x] 2.1 Create `packages/design-system` TS package with `@carbon/react`, `class-variance-authority`, `xstate`; strict tsconfig
- [x] 2.2 Build wrapped Carbon primitives (Button, TextInput, Tile, Tag, Loading) with CVA variants; typecheck passes
- [x] 2.3 Author XState machines: search-mode selector, streaming-answer phases, upload flow; unit-test transitions
- [x] 2.4 Bind the wrapped components into Reflex via `rx.Component` (`library`/`tag`); render one Carbon button through a Reflex page in the browser
- [ ] 2.5 Build responsive app shell (persistent nav, safe-area insets) verified at 320/768/1024/1440px with no horizontal overflow
- [ ] 2.6 Add PWA manifest + service worker (installable, offline app shell); honor `prefers-reduced-motion`; keyboard + screen-reader pass

## 3. Data & persistence (research record)

- [ ] 3.1 Stand up Postgres (docker) with pgvector; define SQLModel/Pydantic models: `chats`, `messages`, `response_blocks`, `sources`, `file_chunks`
- [ ] 3.2 Implement typed answer-block models (`TextBlock`, `SourceBlock`, `SuggestionBlock`, `WidgetBlock`, `ResearchBlock`) with validation
- [ ] 3.3 Implement upload ingestion: PDF/DOCX/TXT chunking + embeddings stored for similarity search
- [ ] 3.4 Implement JSON export/import of a research record; round-trip test
- [ ] 3.5 Build the Library view (list by recency, reopen in one navigation) reading persisted records

## 4. AI brain (DSPy + LangGraph + LangChain + Pydantic)

- [ ] 4.1 Configure LangChain LLM client against the chosen OpenAI-compatible provider; typed config from settings
- [ ] 4.2 Implement DSPy programs + signatures: query classifier, action planner, answer synthesizer; seed few-shot examples and compile
- [ ] 4.3 Build the LangGraph synthesis graph (plan → gather → draft → cite → verify) emitting typed blocks; unit-test the cite node attaches sources
- [ ] 4.4 Implement search providers over SearxNG (web/academic/discussion) + `scrape_url` + `uploads_search`, each returning typed documents

## 5. Durable orchestration (Temporal)

- [ ] 5.1 Add Temporal server + `temporal-ui` to compose; wire Python SDK client + `worker.py` entrypoint in the app package (shares `brain/`/models with web)
- [ ] 5.2 Implement the research workflow: classify → planner loop over the action registry → synthesis, with per-mode iteration budget (speed/balanced/quality)
- [ ] 5.3 Implement activities (classify, web/academic/discussion search, scrape, uploads_search, synthesize) with retry/timeout policies
- [ ] 5.4 Stream blocks to the Reflex client via query/signal + background events; render incrementally through the streaming-answer machine
- [ ] 5.5 Verify durability: kill the worker mid-research and confirm the workflow resumes and completes (red/green)

## 6. Observability (LangSmith + Langfuse)

- [ ] 6.1 Enable LangSmith tracing for LangChain/LangGraph; verify a query yields a trace tree
- [ ] 6.2 Integrate Langfuse callback across LLM/tool calls; correlate spans to the Temporal workflow/run id
- [ ] 6.3 Verify graceful degradation: with an observability backend down, the query still completes and the failure is logged only

## 7. Product parity & UX

- [ ] 7.1 Wire the end-to-end flow in the UI: query input → classified → research progress → streamed cited answer → sources/suggestions/widgets
- [ ] 7.2 Implement query widgets (weather/stock/calculation) as `WidgetBlock` renders
- [ ] 7.3 Time-quantified loading feedback and staggered reveals (<300ms, ease-out); no silent spinners
- [ ] 7.4 Cross-device Playwright tests for the primary navigation and search flows

## 8. Self-host on Hetzner

- [ ] 8.1 Author docker-compose for all services (caddy, web, worker, temporal, postgres, searxng, optional langfuse) with named volumes
- [ ] 8.2 Add Caddyfile with automatic TLS for the configured domain; fail-fast on missing required env
- [ ] 8.3 Provision the Hetzner host (Docker + compose), point DNS, populate `.env`, `docker compose up -d`
- [ ] 8.4 Smoke-test one query end-to-end over HTTPS on the deployed host; confirm traces in LangSmith + Langfuse
- [ ] 8.5 Document backup (Postgres dump) + redeploy/rollback; verify data persists across a redeploy

## 9. Validation & handoff

- [ ] 9.1 Run full gate: `ruff`/`mypy`/`pytest` (Python) and `oxlint`/`tsc`/vitest (TS) to zero
- [ ] 9.2 Lighthouse: Accessibility 100, PWA installable; WCAG-AA contrast verified
- [ ] 9.3 `openspec validate bootstrap-reflex-perplexica --strict`; update specs on any drift; archive on completion
