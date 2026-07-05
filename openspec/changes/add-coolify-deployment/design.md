# Design — add-coolify-deployment

## Context

The Reflex rebuild needs a deployment story that preserves every deployed state and lets the owner return to any of them — "go back in time." The existing `self-host-hetzner` spec covers a bare `docker compose up` with Caddy, which has no history or rollback surface. This design records the decisions that turn that into a Coolify-managed, rollbackable deployment on an isolated Hetzner project.

Verified account topology (Hetzner API, 2026-07-06): six projects; only `byoa` has a server — `byoa` cpx22 `178.105.136.131` running **Coolify 4.0.0** (Traefik v3.6, Let's Encrypt), hosting the legacy perplexica + a byoa app. The `perplexica` project is empty (0 servers, 0 SSH keys). Two project tokens exist: `HETZNER_PERPLEXICA_KEY` (staging) and `HETZNER_PERPLEXICA_PRODUCTION` (production).

## Decisions

### D1 — Coolify as the deployment control plane (not Vercel, not bare compose)
Reflex serves a persistent FastAPI + WebSocket backend; Vercel's serverless/edge model does not hold those connections well, so Vercel is rejected despite giving the desired history for free. Bare `docker compose up` (the current spec) has no history/rollback surface. Coolify is a self-hosted PaaS that provides exactly the wanted properties — per-deploy history, one-click rollback, git-push auto-deploy, per-PR previews — and is already proven in this account on the `byoa` box. **Chosen: Coolify.** Reflex Cloud was considered but keeps us off our own infra and the existing `deploy/` compose.

### D2 — New host in the `perplexica` project (not the byoa Coolify)
The rebuild gets a dedicated host in the empty `perplexica` project rather than another app on the byoa Coolify. Rationale: clean separation ("byoa is byoa"), independent blast radius, and the `perplexica` domain/tokens already exist for it. Production host uses `HETZNER_PERPLEXICA_PRODUCTION`; staging uses `HETZNER_PERPLEXICA_KEY`. An SSH key must be uploaded to the project first (currently zero) or provisioning falls back to an emailed root password.

### D3 — Coolify consumes the existing compose; its Traefik replaces the compose Caddy
The app stack in `deploy/docker-compose.yml` (web, worker, SurrealDB, Temporal + its Postgres, SearxNG) stays the source of truth, deployed via Coolify's **Docker Compose** application type. Coolify's managed Traefik provides the reverse proxy + Let's Encrypt TLS, so the in-compose **Caddy service is dropped in the Coolify variant** to avoid two proxies fighting for 80/443. The bare-compose path keeps Caddy as the documented fallback. Hence the spec's TLS requirement becomes path-aware rather than Caddy-specific.

### D4 — Domain cutover, deferred
Legacy perplexica currently owns `perplexica.stussysenik.com` (A → byoa box). The rebuild deploys first on an interim subdomain (e.g. `v2.perplexica.stussysenik.com`); at go-live the A-record re-points to the perplexica-project host and the legacy Coolify app is retired, so names match reality (byoa box = only byoa). Coolify retains the legacy image, so retirement is reversible.

### D5 — Rollback model
Coolify retains the built image per deployment; "go back in time" = open the application's Deployments list and redeploy any prior release, which is near-instant. This covers *interacting with* any past state on demand. It does not keep every past version simultaneously live (unlike Vercel's permanent preview URLs) — acceptable, since running N always-on stacks on one host is not viable and unnecessary for a portfolio piece.

### D6 — Optional literal visual timeline
To *see* (not just re-run) every deployed state, an optional CI step runs Playwright against each deploy and commits a screenshot + commit SHA + timestamp into a `deploys/` gallery — a permanent visual record independent of whether that container still runs. Marked optional; not required to satisfy the core capability.

## Risks / Trade-offs
- **Two proxies risk** (Caddy + Traefik) if the compose is deployed unmodified under Coolify — mitigated by D3 (drop Caddy in the Coolify variant).
- **Single-host durability**: Coolify + app on one cx32 means the box is a single point of failure; Coolify's own config should be backed up alongside the SurrealDB export the existing spec already requires.
- **Provisioning without an SSH key** silently degrades to password auth — the provision step must assert a key is present first.
