# Complete Perplexica Parity

## Why

The bootstrap change proved the hard interop risk (Reflex ↔ Carbon/CVA/XState via
`packages/design-system`) and stood up the workspace, but the product itself — the
durable research loop, the typed AI brain, persistence, and deployment — is unbuilt,
and its persistence decision (Postgres + pgvector) is superseded by the user's
directive to self-host **SurrealDB inside this project's compose stack**. This change
is the single authoritative spec that takes the repo from scaffold to a finished,
deployed, portfolio-grade product: full feature parity with the reference Perplexica
(`~/Desktop/perplexica`) **plus** the features the reference scaffolded but never
wired (uploads search, query widgets, suggestions, chat permalinks).

## What Changes

- **Supersedes `bootstrap-reflex-perplexica` sections 3–9.** That change's completed
  work (workspace, design-system package, Reflex bindings) is the baseline; its
  unimplemented scope is re-specified here — corrected for SurrealDB — and it will be
  archived without syncing its delta specs. This change's specs are authoritative.
- **Persistence moves to SurrealDB** (BREAKING vs the bootstrap design): chats,
  messages, response blocks, sources, uploads + chunk embeddings (HNSW vector index,
  cosine KNN), library lifecycle (bookmark/archive/trash + 30-day purge), and shared
  links all live in a self-hosted SurrealDB service in this project's docker-compose
  — dev and prod. Temporal keeps its own bundled PostgreSQL for internal workflow
  history only (Temporal does not support SurrealDB); no application data lives there.
- **The durable research loop is built**: Temporal workflow running classify →
  planner-driven action registry (`web_search`, `academic_search`,
  `discussion_search`, `scrape_url`, `uploads_search`, `done`) → LangGraph/DSPy
  synthesis, with per-mode iteration caps and soft time budgets
  (speed 2/~7s, balanced 6/~16s, quality 25/~35s), streamed to the client as typed
  blocks with stage attribution and live ETA.
- **Parity-plus product surface**: home + chat thread, `/c/{chat_id}` permalinks
  (the reference's chat is ephemeral client-state — we fix that), Discover topic
  rubrics, Library with Chats/Bookmarks/Archive/Trash tabs, Settings (theme, default
  mode, per-mode iteration/budget config), `/s/{slug}` read-only shares, the
  per-answer action bar (copy variants, share, bookmark, export Markdown/PDF,
  text-to-speech), `/` focus shortcut, inline `[n]` citations that open/scroll the
  sources panel.
- **Finishes what the reference left dark**: uploads (PDF/DOCX/TXT → chunks →
  embeddings → `uploads_search` action → attach UI), weather/stock/calculation
  widget blocks actually rendered, and suggestions actually generated.
- **Deployed**: one-command compose bring-up behind Caddy auto-TLS on the existing
  Hetzner instance, provisioned via the `HETZNER_PERPLEXICA_KEY` /
  `HETZNER_BYOA_KEY` API tokens already present in `.env.local`.

## Capabilities

### New Capabilities

<!-- openspec/specs/ is empty (bootstrap was never synced), so all capabilities are
     new here even where they refine bootstrap's unsynced deltas. -->

- `design-system`: The wrapped `@carbon/react` + CVA + XState component library, its
  Reflex bindings, the responsive PWA shell, WCAG-AA accessibility, reduced motion,
  and the parity component set (message thread, sources panel, progress timeline,
  action bar, uploader, widget cards).
- `search-orchestration`: Temporal-durable agentic loop — classification (including
  skip-search, widget, and standalone-follow-up routing), the action registry with
  parallel execution, per-mode iteration caps + soft time budgets (runtime-editable),
  and SearxNG-backed search providers.
- `answer-synthesis`: DSPy compiled programs + LangGraph graph emitting
  Pydantic-typed blocks (`text`, `source`, `suggestion`, `widget`, `research`)
  streamed incrementally with inline `[n]` citations; suggestions and widgets are
  real, not vestigial.
- `research-record`: SurrealDB-persisted sovereign record — chats, messages, blocks,
  sources, uploads + vector-indexed chunks, library lifecycle with timed purge,
  shared links, JSON export/import.
- `product-surface`: The user-facing routes and interactions — home/chat,
  `/c/{chat_id}`, discover, library tabs, settings, shared pages, answer action bar,
  keyboard shortcuts, theming, progress/failure UX.
- `observability`: LangSmith + Langfuse tracing of every LLM/tool call, correlated to
  Temporal workflow ids, degrading gracefully.
- `self-host-hetzner`: Compose topology (caddy, web, worker, surrealdb, temporal +
  scoped postgres, searxng, optional langfuse), Caddy auto-TLS, env contract,
  Hetzner provisioning via the stored API tokens, backup/restore including SurrealDB
  export.

### Modified Capabilities

<!-- None: openspec/specs/ has no synced specs yet. -->

## Impact

- **Code**: `reflex_perplexica/` grows from 5 UI modules to the full package layout
  (models, db, brain, workflows, observability, states split per surface);
  `packages/design-system` gains the parity components and machines; `tests/` and
  `deploy/` are created. Exact target tree is specified in `design.md`.
- **Dependencies added (Python)**: `temporalio`, `dspy`, `langgraph`, `langchain`,
  `langfuse`, `langsmith`, `surrealdb`, `pydantic-settings`, upload parsing
  (`pypdf`, `python-docx`), `pytest` + `pytest-asyncio`; (TS): parity components
  only — no new runtime libraries beyond Carbon/CVA/XState.
- **Infrastructure**: SurrealDB service (RocksDB volume) added to compose for dev and
  prod; Temporal server + its scoped PostgreSQL; SearxNG; Caddy; the existing
  Hetzner instance is the deploy target (tokens in `.env.local`, never committed).
- **Removed/retired**: the bootstrap change's Postgres/pgvector plan and its
  placeholder `SearchState.submit` toast; `.env.example` is rewritten for the
  SurrealDB-based contract.
