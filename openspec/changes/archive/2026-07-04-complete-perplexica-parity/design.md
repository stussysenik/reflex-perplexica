# Design — complete-perplexica-parity

## Context

The baseline (bootstrap change, sections 1–2) is done and proven: a pnpm + uv
workspace, `packages/design-system` (Carbon + CVA + XState, strict TS, machine unit
tests), and working Reflex bindings via
`library="@reflex-perplexica/design-system@file:../packages/design-system"` (the
`file:` protocol is load-bearing — Reflex 0.9.6 mis-parses bare relative specs; see
`reflex_perplexica/design_system.py` docstring). Five Reflex pages render static
UI; `SearchState.submit` is a placeholder toast.

A full inventory of the reference (`~/Desktop/perplexica` — RedwoodJS SPA +
Elixir/Phoenix GraphQL backend, Postgres/pgvector) established the exact parity
surface **and its dark corners**: uploads are scaffolded but unwired, widget
classification flags are never rendered, suggestion blocks are always empty, and
chats have no permalink route (client-ephemeral, recoverable only via Library).
This change targets parity-plus: everything the reference ships, plus those four
finished properly.

Constraints: stack is fixed (Reflex, Carbon, DSPy/LangGraph/LangChain/Pydantic,
Temporal, LangSmith+Langfuse, SearxNG, Hetzner + Caddy). Persistence is fixed by
user directive: **SurrealDB, self-hosted inside this project's compose stack**.

## Goals / Non-Goals

**Goals:**
- Ship the complete product: durable research loop, typed streamed answers,
  sovereign SurrealDB record, full page surface, deployed on the Hetzner box.
- Parity-plus: uploads → `uploads_search`, rendered widgets, generated
  suggestions, `/c/{chat_id}` permalinks.
- Every layer tested at the level that serves the product: machine unit tests,
  brain unit tests with a fake LLM, a workflow durability (kill-the-worker)
  test, repository tests against real SurrealDB, Playwright cross-device e2e.

**Non-Goals:**
- User accounts/auth. The reference's GitHub sign-in is Redwood plumbing, not
  product; this is a single-user self-hosted box. (Caddy can add basic-auth at
  the edge if ever needed.)
- i18n, semantic answer cache (off by default in the reference), multi-user
  collaboration, Brave/Exa paid search providers (SearxNG is the backend).
- WCAG-AAA (target AA).

## Target structure (authoritative)

The final tree. Implementation MUST converge on exactly this shape; deviations go
through spec update, not drift. `(=)` exists today, `(+)` new, `(~)` reshaped.

```
reflex-perplexica/
├── rxconfig.py                      (=) Reflex app config
├── pyproject.toml                   (~) + temporalio, dspy, langgraph, langchain,
│                                        langfuse, langsmith, surrealdb,
│                                        pydantic-settings, pypdf, python-docx,
│                                        pytest(-asyncio); ruff+mypy config
├── package.json                     (~) root scripts: lint / typecheck / test / check
├── pnpm-workspace.yaml              (=)
├── .oxlintrc.json  .npmrc           (=)
├── .env.example                     (~) rewritten contract (see Decisions/D8)
├── assets/
│   ├── app.css  favicon.ico         (=)
│   ├── manifest.webmanifest         (+) PWA manifest
│   └── icons/                       (+) PWA icons (192/512/maskable)
├── packages/design-system/          (=) package.json, tsconfig.json
│   └── src/
│       ├── index.ts  lib/cn.ts      (=)
│       ├── components/              (~) existing Button/TextInput/Tile/Tag/Loading
│       │                                + CitedText, SourceCard, SuggestionChips,
│       │                                WidgetCard, ProgressTimeline, ActionBar,
│       │                                FileUploader, ModeSelector
│       └── machines/                (~) searchMode, streamingAnswer, upload (=)
│                                        + machines.test.ts extended per component
├── reflex_perplexica/
│   ├── __init__.py                  (=)
│   ├── reflex_perplexica.py         (~) app entry: pages, PWA head, theme
│   ├── config.py                    (+) pydantic-settings Settings; fail-fast on
│   │                                    missing required env
│   ├── design_system.py             (~) bindings for every wrapped component
│   ├── models/                      (+) Pydantic, the shared type spine
│   │   ├── blocks.py                    TextBlock/SourceBlock/SuggestionBlock/
│   │   │                                WidgetBlock/ResearchBlock + StreamEvent
│   │   ├── record.py                    Chat/Message/Upload/SharedLink/ModeConfig
│   │   └── classify.py                  Classification result + action plans
│   ├── db/                          (+) SurrealDB layer
│   │   ├── schema.surql                 versioned schema: tables, fields, HNSW index
│   │   ├── client.py                    async client from Settings; applies schema
│   │   └── repos/                       chats.py, uploads.py, shares.py, modes.py
│   ├── brain/                       (+) the AI brain (imported by workflows only)
│   │   ├── llm.py                       LangChain chat/embedding clients
│   │   ├── programs/                    DSPy: classifier.py, planner.py,
│   │   │                                synthesizer.py, suggester.py
│   │   │   └── compiled/                checked-in compiled artifacts (build outputs)
│   │   ├── graph/synthesis.py           LangGraph plan→gather→draft→cite→verify
│   │   └── providers/                   searxng.py, scrape.py, uploads.py, widgets.py
│   ├── workflows/                   (+) Temporal
│   │   ├── research.py                  ResearchWorkflow (loop control flow)
│   │   ├── activities.py                classify/search/scrape/uploads/synthesize/persist
│   │   └── worker.py                    second entrypoint (deploy: `worker` service)
│   ├── observability/tracing.py     (+) LangSmith + Langfuse init, workflow-id tags
│   ├── states/                      (~) replaces state.py; one module per surface:
│   │   │                                shell.py, search.py, chat.py, library.py,
│   │   │                                settings.py, discover.py, uploads.py
│   ├── components/                  (~) shell.py, composer.py (=) + thread.py,
│   │                                    blocks.py, progress.py, sources.py,
│   │                                    action_bar.py
│   └── pages/                       (~) home.py, discover.py, library.py,
│                                        settings.py (=) + chat.py (/c/[chat_id]),
│                                        shared.py (/s/[slug]); shared.py (helpers)
├── tests/                           (+)
│   ├── unit/                            models, planner/graph with fake LLM, widgets
│   ├── integration/                     repos vs real SurrealDB; workflow durability
│   │                                    (kill worker mid-run); uploads pipeline
│   └── e2e/                             Playwright: nav + search + library flows
│                                        at 320/768/1024/1440
├── deploy/                          (+)
│   ├── docker-compose.yml               prod: caddy, web, worker, surrealdb,
│   │                                    temporal, temporal-postgres, searxng
│   │                                    (+ optional langfuse profile)
│   ├── docker-compose.dev.yml           dev deps only: surrealdb, temporal(+ui), searxng
│   ├── Dockerfile                       multi-stage; one image, two commands (web/worker)
│   ├── Caddyfile                        auto-TLS for $APP_DOMAIN
│   ├── searxng/settings.yml
│   └── scripts/provision.sh             hcloud bootstrap via HETZNER_PERPLEXICA_KEY
└── openspec/                        (=)
```

## Decisions

Bootstrap decisions D1 (Reflex full-stack), D2 (design-system interop + strict
Reflex-owns-app-state / XState-owns-widget-state boundary), D3 (Temporal loop), D4
(DSPy compiles / LangGraph orchestrates / LangChain adapts / Pydantic types), D5
(typed block streaming over the Reflex state channel), D7 (dual LangSmith +
Langfuse) are **carried forward unchanged** — restated here only where refined.

### D6′. SurrealDB is the sovereign record (replaces Postgres + pgvector)

One multi-model database serves every persistence need the reference splits
across Postgres + pgvector + jsonb: document-shaped messages (`blocks` is a typed
array field, no jsonb impedance), record links (`chat->messages`), native vector
search (`DEFINE INDEX ... HNSW DIMENSION 1024 DIST COSINE` + `<|k|>` KNN
operator) for upload chunks, and datetime-nullable lifecycle fields
(`bookmarked_at/archived_at/trashed_at`) for the Library. Schema lives in
`db/schema.surql` (SCHEMAFULL tables), applied idempotently by `db/client.py` at
startup; access goes through the official async `surrealdb` Python SDK over
WebSocket. Repositories return Pydantic models — SurrealQL never leaks past
`db/repos/`. **Alternatives**: Postgres+pgvector (bootstrap's plan — two systems'
worth of modeling for document data; superseded by directive), SQLite (no vector
story). **Consequence**: Temporal cannot use SurrealDB; it gets its own
PostgreSQL container (`temporal-postgres`) holding only Temporal's internal
history — zero application data, invisible to the app.

### D9. Iteration budgets match the reference and are runtime-editable

`speed 2 / 7 000 ms`, `balanced 6 / 16 000 ms`, `quality 25 / 35 000 ms` —
max-iterations is a hard cap, the ms budget is soft (checked before each new
iteration). Stored in SurrealDB (`mode_config` table, seeded by schema), editable
from Settings with reset-to-default, cached in-process. This mirrors the
reference's `search_mode_configs` exactly (its balanced=6, not 8 — fix
`state.py`'s comment when splitting it).

### D10. Streaming path: workflow → Reflex background event → XState

Activities append typed blocks/patches to the workflow's state; the workflow
exposes them via a Temporal **query**; the chat page's `rx.background` task polls
the query (~250 ms), applies new events to Reflex state, and the design-system
`streamingAnswer` machine renders phases (`classifying → researching → answering
→ done/error`). Every stream event carries `step` and `elapsed_ms` so the
progress UI can attribute stage and live ETA ("Waiting on classifier · 2.1 s",
"failed in research after 12 s") like the reference. On completion a `persist`
activity writes the final record to SurrealDB — so a chat reopened from
`/c/{chat_id}` or the Library renders identically from persisted blocks.
**Alternative**: Temporal signals pushed to a channel — more moving parts than a
poll at this latency; rejected.

### D11. Parity-plus features get real, keyless implementations

- **Uploads**: PDF/DOCX/TXT via `pypdf`/`python-docx`; ~1 000-char chunks,
  embedded with the configured embedding model (1024-dim), stored in
  `upload_chunk` under the HNSW index; `uploads_search` runs KNN cosine and is
  planned by the LLM only when the chat has attachments.
- **Widgets**: classification flags map to `WidgetBlock`s rendered as Carbon
  cards — weather via Open-Meteo (keyless), stock via Stooq CSV (keyless),
  calculation evaluated in-process (`decimal` + a safe expression parser — never
  `eval`). Widget fetch runs parallel to research, never blocks the answer.
- **Suggestions**: a DSPy `suggester` program generates 3–5 follow-up questions
  from the final answer + sources; clicking one submits it as a new query.
- **Chat permalinks**: every chat gets `/c/{chat_id}` (SurrealDB id) from first
  submit; Home redirects there, fixing the reference's ephemeral-chat flaw.

### D12. Test strategy is layer-matched, enforced by the root `check`

`pnpm check` = oxlint + `tsc --noEmit` + vitest (machines) + ruff + mypy +
pytest. Unit tests stub the LLM (deterministic fake honoring DSPy signatures) —
planner loop, graph nodes (cite attaches sources), block validation, widget
providers (recorded fixtures). Integration tests run against the
`docker-compose.dev.yml` services: repos against real SurrealDB (schema, KNN,
purge), the uploads pipeline, and the durability red/green: start a quality-mode
research, `SIGKILL` the worker mid-iteration, restart, assert the workflow
resumes and completes. E2e: Playwright against the dev server at the four
canonical widths. LLM-dependent paths are behind fakes in CI; a marked
`@pytest.mark.live` suite exercises the real provider manually.

### D13. Deploy targets the existing Hetzner instance via stored API tokens

`HETZNER_PERPLEXICA_KEY` and `HETZNER_BYOA_KEY` (Hetzner Cloud API tokens,
already in untracked `.env.local`) drive provisioning: `deploy/scripts/
provision.sh` uses `hcloud` with `HETZNER_PERPLEXICA_KEY` (this project's
Hetzner project) to ensure the server, firewall (22/80/443), and DNS target;
`HETZNER_BYOA_KEY` is a second project's token kept available for cross-project
resources and otherwise unused here. Tokens never enter images, compose files,
or the repo — they exist only in `.env.local` (local) and the operator's shell.
Runtime secrets on the box live in `/opt/reflex-perplexica/.env` from
`.env.example`. `Dockerfile` is multi-stage (pnpm build of design-system → uv
sync → `reflex export`-based web stage; worker runs the same image with
`python -m reflex_perplexica.workflows.worker`).

## Risks / Trade-offs

- [SurrealDB is the newest piece — SDK/HNSW maturity] → Pin server + SDK
  versions; repos are the only SurrealQL surface, so a fallback swap stays
  localized; integration tests run against the same pinned image as prod.
- [Temporal query-polling adds ~250 ms block latency] → Acceptable against
  7–35 s research budgets; coalesce text patches (~24 chars like the reference).
- [Reflex ↔ React interop friction on new components] → Same discipline that
  already works: smoke-test each wrapped component alone before composing;
  remember the bun deep-copy caveat (rebuild `dist/` requires reinstall).
- [DSPy compilation needs a metric/dataset] → Seed hand-written few-shot examples
  per program; compiled artifacts are checked-in build outputs under
  `brain/programs/compiled/`; re-compilation is a scripted, deliberate act.
- [Keyless widget providers (Open-Meteo/Stooq) can rate-limit or drift] →
  Widgets degrade to omission (answer never blocks on a widget); providers sit
  behind one interface in `brain/providers/widgets.py`.
- [Single box runs web+worker+temporal+surreal+searxng] → Size CPX31+; compose
  memory limits per service; documented backup = SurrealDB export + volume
  snapshot.

## Migration Plan

Greenfield data (nothing persisted yet). Code migration: `state.py` splits into
`states/` in the first implementation slice (pages import from `states.*`), and
`bootstrap-reflex-perplexica` is archived **without spec sync** once this change
is approved. Deploy sequence: provision (D13) → populate `/opt/.../.env` → DNS A
record → `docker compose up -d` → Caddy obtains TLS → smoke query over HTTPS →
verify traces in LangSmith + Langfuse. Rollback: redeploy previous image tag;
`surrealdb` and `temporal-postgres` named volumes preserve all state.

## Open Questions

- Which LLM provider key for first deploy (NVIDIA NIM per reference vs the GLM
  Modal endpoint already available as `GLM_MODAL_KEY`)? Default plan: GLM Modal
  first (key on hand), NIM as the alternative — both OpenAI-compatible, switch
  is config-only.
- Langfuse self-hosted on the box (heavier compose profile) vs Langfuse Cloud
  for v1 — default: Cloud for v1, `langfuse` compose profile ready but off.
- Exact purpose of `HETZNER_BYOA_KEY` (which Hetzner project it scopes) — needs
  one-line confirmation from the user before provision day; unused by default.
