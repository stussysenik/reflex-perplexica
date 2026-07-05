## Why

The reference Perplexica (`~/Desktop/perplexica`, Next.js) delivers research-grade,
source-traceable AI search, but its agentic research loop runs in an in-memory
Node `EventEmitter` on a global `Map`: sessions are lost on crash, there is no
supervision, no persistence of in-flight work, and **no observability** (its own
`project.md` lists these as the top known issues). We are re-creating the product as
a single-language **Reflex (Python)** full-stack app whose research loop is a
**durable Temporal workflow**, whose answers are typed and traced end-to-end, and
whose visuals are governed by explicit state machines — a canonical, self-hostable
portfolio project that is correct by construction rather than best-effort.

## What Changes

- **New codebase, Reflex-first.** Recreate Perplexica's UX (query → classified →
  parallel agentic research → streamed cited answer, with Library/history) as a
  Reflex app that compiles to React. Full feature parity with the reference is the
  target. **BREAKING**: not a fork — a ground-up rebuild; no Next.js code is reused.
- **Durable orchestration.** Replace the in-memory `EventEmitter`/`SessionManager`
  loop with a **Temporal** workflow: query classification, parallel search actions,
  the 2–25 iteration researcher loop, and context assembly become durable,
  crash-recoverable, and replayable activities/child-workflows.
- **Typed AI brain.** Answer synthesis is built with **DSPy** (compiled prompt
  programs), **LangGraph** (agent graph orchestration), and **LangChain** (LLM/tool
  abstractions), with every payload a **Pydantic** model. Structured answer blocks
  (Text / Source / Suggestion / Widget / Research) stream to the client.
- **Dual-layer observability.** Every LLM call and workflow step is traced through
  **LangSmith** and **Langfuse** — closing the reference's biggest gap.
- **Deterministic, accessible UI.** A **design-system** package wraps
  `@carbon/react` with **CVA** variants and **XState** machines for the genuinely
  stateful widgets (search-mode FSM, streaming-answer FSM); Reflex binds these as
  custom components. Responsive + native-PWA feel across 320/768/1024/1440px,
  WCAG-AA, `prefers-reduced-motion` respected.
- **Self-hosted on Hetzner.** One-command docker-compose stack (Reflex app, Temporal
  server, Postgres, SearxNG, workers) behind Caddy with automatic TLS — no serverless
  dependency, no vendor lock-in.

## Capabilities

### New Capabilities
- `design-system`: Wrapped `@carbon/react` + CVA + XState React component library and
  its Reflex bindings; responsive PWA-feel shell, deterministic FSM-driven
  interactions, WCAG-AA accessibility, reduced-motion support.
- `search-orchestration`: Temporal-durable agentic research loop — query
  classification, the action registry (`web_search`, `scrape_url`, `academic_search`,
  `discussion_search`, `uploads_search`, `done`), parallel action execution, the
  speed/balanced/quality iteration budget, and SearxNG-backed search providers.
- `answer-synthesis`: DSPy + LangGraph + LangChain answer generation over assembled
  context, emitting Pydantic-typed structured blocks streamed incrementally with
  inline source citations.
- `research-record`: Durable, portable, exportable persistence of the research record
  (chats, messages, response blocks, sources, uploaded files) in Postgres via typed
  models — the sovereign record that outlives any single renderer.
- `observability`: End-to-end tracing of LLM calls, tool/action invocations, and
  workflow steps through LangSmith and Langfuse, with cost/latency attribution.
- `self-host-hetzner`: Reproducible self-hosted deployment on a Hetzner host —
  docker-compose service topology, Caddy reverse proxy with automatic TLS,
  environment/secrets management, and a one-command bring-up.

### Modified Capabilities
<!-- None. Greenfield repo; no existing specs in openspec/specs/. -->

## Impact

- **Greenfield repo** at `/Users/s3nik/Desktop/reflex-perplexica` — new pnpm + uv
  polyglot workspace. No existing code is modified.
- **New runtime dependencies**: Reflex, Temporal (server + Python SDK), DSPy,
  LangChain, LangGraph, LangSmith SDK, Langfuse SDK, Pydantic, SQLModel/psycopg,
  SearxNG; and on the frontend `@carbon/react`, `class-variance-authority`, `xstate`.
- **New infrastructure**: Hetzner host running docker-compose (app, worker, Temporal,
  Postgres, SearxNG) behind Caddy; secrets for LLM/search providers and observability.
- **External services**: an LLM provider (OpenAI-compatible; NVIDIA NIM / Zhipu GLM
  per reference), a search backend (SearxNG/Brave), and LangSmith + Langfuse projects.
