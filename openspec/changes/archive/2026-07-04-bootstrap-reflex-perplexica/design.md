## Context

The reference Perplexica is a Next.js app whose agentic research loop lives in an
in-memory `SessionManager` (Node `EventEmitter` over a global `Map`). Its own
`openspec/project.md` records the consequences: sessions lost on crash, no
supervision, no persistence of in-flight work, single-process (no crash isolation),
and no observability.

We are rebuilding the product ground-up as a **single-language Reflex (Python)**
application, self-hosted on **Hetzner**. Reflex compiles Python components to a
Next.js/React frontend and runs a Python backend over a WebSocket state channel, so
one language spans UI, state, orchestration glue, and the AI brain — while still
allowing real React libraries (`@carbon/react`, CVA, XState) to be wrapped as custom
components. The constraints that shape this design: it must reach **feature parity**
with the reference, be **correct by construction** (durable, typed, traced), and run
**self-hosted with one command** on commodity infrastructure.

## Goals / Non-Goals

**Goals:**
- Feature parity with reference Perplexica: query classification, parallel widgets,
  the 2–25 iteration agentic researcher loop, action registry, streamed cited answers
  with Sources/Suggestions/Widgets, and a Library of past research.
- The research loop is **durable**: survives worker/process crashes and is replayable
  (Temporal). No in-flight state lives only in memory.
- The AI brain is **typed and traced**: Pydantic models at every boundary; LangSmith
  + Langfuse capture every LLM call and workflow step.
- **Deterministic, accessible UI**: interaction complexity modeled as explicit XState
  machines; Carbon design language; WCAG-AA; responsive 320→1440px; PWA install +
  offline shell; `prefers-reduced-motion` honored.
- **One-command self-host** on Hetzner via docker-compose + Caddy automatic TLS.

**Non-Goals:**
- Multi-user collaboration, community feeds, plugin marketplace (reference's mid/long
  term vision) — out of scope for this bootstrap.
- Serverless/Vercel deployment. Deliberately self-hosted.
- Reusing any reference Next.js/TypeScript source. This is a rebuild, not a port.
- Full WCAG-AAA (target AA, as the reference does today).

## Decisions

### D1. Reflex as the full-stack framework (vs Next.js + separate Python API)
Reflex unifies UI, server state, and the Python AI stack (DSPy/LangGraph/Pydantic)
in one language and one deploy unit, which suits a self-hosted single-box target and
a portfolio "I built the whole thing" story. **Alternative considered**: polyglot
Next.js frontend + FastAPI Python brain — more idiomatic for CVA/XState/Carbon but
two languages, two deploy units, and a network hop the single-box Hetzner target does
not need. **Trade-off accepted**: CVA/XState/Carbon are not Reflex-native and require
the wrapping layer in D2.

### D2. React interop via a real TS `design-system` package wrapped by Reflex
`@carbon/react` (base components), **CVA** (typed variant → className), and **XState**
(machines for genuinely stateful widgets) are authored as a real React/TS package
under `packages/design-system`. Reflex binds them with `rx.Component`
(`library=`/`tag=`), so the compiled Next.js frontend loads them as normal npm React
components. **Boundary rule**: Reflex owns *server/app* state (query lifecycle,
persisted record, streaming); XState owns *ephemeral in-widget interaction* state
(search-mode selector, streaming-answer phases, upload flow). No state is owned by
both. **Alternative considered**: pure Reflex styling with no CVA/XState — simpler but
discards the requested deterministic-FSM approach and Carbon's system; rejected.

### D3. Temporal workflow for the research loop (vs in-memory loop)
The researcher loop is a Temporal **workflow**; each side-effecting step
(classify, web_search, scrape_url, academic_search, discussion_search,
uploads_search, synthesize) is an **activity** with retries and timeouts. Iteration
budget (speed=2, balanced≈8, quality≤25) is workflow control flow. Streaming to the
client uses Temporal **queries**/**signals** + Reflex background events, not a global
`Map`. This gives crash recovery, deterministic replay, and per-activity retry.
**Alternative considered**: Reflex background tasks + Postgres checkpoints — hand-rolls
what Temporal already guarantees; rejected. **Alternative considered**: LangGraph's own
persistence/checkpointer as the durability layer — kept for *graph* state, but Temporal
remains the cross-activity durability + retry boundary (see D4).

### D4. AI-brain layering: DSPy compiles, LangGraph orchestrates, LangChain adapts
- **DSPy** defines and *compiles* the prompt programs (query classifier, action
  planner, answer synthesizer) into optimized signatures — the reference hand-writes
  these prompts; DSPy makes them measurable and tunable.
- **LangGraph** orchestrates the answer-synthesis graph (plan → gather → draft →
  cite → verify) as nodes/edges within a single Temporal activity.
- **LangChain** provides the LLM/tool/document abstractions the above build on
  (chat models, retrievers, document loaders for uploads).
- **Pydantic** types every input/output crossing an activity or the client boundary.
This is a layered composition, not redundancy: DSPy = *what to ask*, LangGraph =
*in what order*, LangChain = *through what adapters*, Pydantic = *in what shape*.
**Alternative considered**: LangGraph alone (no DSPy) — loses prompt optimization;
DSPy alone (no LangGraph) — loses explicit graph control. Both requested; both earn a
distinct role.

### D5. Structured streaming block protocol (Pydantic-typed)
Answers stream as a sequence of typed blocks — `TextBlock`, `SourceBlock`,
`SuggestionBlock`, `WidgetBlock`, `ResearchBlock` — mirroring the reference. Blocks are
Pydantic models; incremental updates are applied client-side and rendered by the
XState streaming-answer machine. Transport is Reflex's state channel (WebSocket)
rather than the reference's NDJSON-over-HTTP, because Reflex already owns a live
state connection.

### D6. Persistence: Postgres + typed models (the sovereign record)
Chats, messages, response blocks, sources, and uploaded-file chunk embeddings persist
in **Postgres** (pgvector for embeddings) via SQLModel (Pydantic-backed). The record
is exportable to JSON so it is never captive to this renderer — honoring the
reference's "sovereign record" north star. **Alternative considered**: SQLite (the
reference default) — fine single-box, but Postgres + pgvector is already required for
Temporal-scale concurrency and embedding search, so standardize on it.

### D7. Observability: LangSmith + Langfuse, both, on purpose
LangChain/LangGraph calls auto-trace to **LangSmith** (native integration, best graph
view). **Langfuse** captures the same traces plus cost/latency/eval dashboards and is
self-hostable on the same Hetzner box (no external dependency for the core loop).
Running both is a deliberate portfolio demonstration and a redundancy: if either
provider is down, tracing continues.

### D8. Self-host topology on Hetzner
docker-compose services: `caddy` (TLS/reverse proxy) → `web` (Reflex) →
`worker` (Temporal Python workers) → `temporal` (server + `temporal-ui`) →
`postgres` (app + Temporal persistence + pgvector) → `searxng` (search backend) →
optional `langfuse`. One `docker compose up -d` after `.env` is populated. Caddy
handles automatic Let's Encrypt TLS from the domain.

## Risks / Trade-offs

- **Reflex ↔ React wrapping friction** (Carbon/CVA/XState) → Isolate all interop in
  `packages/design-system`; keep the Reflex/React state boundary (D2) strict; smoke-test
  each wrapped component in isolation before composing.
- **Temporal adds operational weight** (extra services on one box) → Accept for
  durability; co-locate Temporal persistence in the same Postgres; document resource
  sizing for the Hetzner instance.
- **Four AI libraries risk over-engineering** → Enforce the D4 role split in review;
  each library must own a distinct layer or be cut. No library used decoratively.
- **DSPy compilation needs a metric/dataset** → Start with hand-seeded few-shot
  examples and a small eval set; treat compiled artifacts as checked-in build outputs.
- **Streaming over Reflex WebSocket vs NDJSON** → Validate backpressure and reconnect
  behavior early with a long-running quality-mode query.
- **Single-box Hetzner is a SPOF** → Acceptable for a self-hosted portfolio; document
  backup (Postgres dumps) and the path to splitting services later.

## Migration Plan

Greenfield — no data migration. Deployment sequence:
1. Provision Hetzner host, DNS A-record → host, install Docker + compose.
2. Populate `.env` (LLM key, SearxNG, LangSmith, Langfuse, Postgres, domain).
3. `docker compose up -d`; Caddy obtains TLS; Temporal + Postgres initialize schemas.
4. Smoke-test one query end-to-end; confirm traces in LangSmith + Langfuse.
**Rollback**: `docker compose down`; redeploy previous image tag; Postgres volume and
research record are preserved across redeploys.

## Open Questions

- Primary LLM provider for first run — reuse reference's NVIDIA NIM / Zhipu GLM keys
  from `~/Desktop/perplexica/.env.local`, or a fresh OpenAI-compatible key?
- Langfuse: self-host on the Hetzner box (adds services) or use Langfuse Cloud for the
  first deploy?
- Hetzner instance size — a CPX31/CPX41-class box is the likely floor for
  Temporal + Postgres + SearxNG + Reflex together; confirm before provisioning.
