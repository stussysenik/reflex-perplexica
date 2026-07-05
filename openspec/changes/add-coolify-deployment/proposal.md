# Add Coolify Deployment

## Why

`self-host-hetzner` today specifies a bare `docker compose up` on a hand-provisioned host with Caddy for TLS. That ships the app but throws away its history: there is no record of what was deployed when, no one-click way to return to a prior good state, and no reachable control plane an operator can open to see or revert deployments. The product owner explicitly wants Vercel-style "go back in time to any deployed state" — which for a Reflex app (a persistent FastAPI + WebSocket backend, a poor fit for Vercel's serverless model) is best served by a self-hosted PaaS.

Coolify is already proven in this account: the `byoa` Hetzner project runs Coolify 4.0.0 (Traefik + Let's Encrypt) hosting the *legacy* perplexica. This change makes Coolify the deployment control plane for the Reflex rebuild, deploys it into the dedicated, currently-empty `perplexica` Hetzner project (keeping `byoa` untouched — "byoa is byoa"), and documents where to reach it and how to roll back. Coolify consumes the existing `deploy/docker-compose.yml` unchanged, so the app stack is not rebuilt — it gains a history/rollback layer around it.

## What Changes

- **Coolify control plane**: deployment is orchestrated by Coolify, which retains every release as an immutable, individually rollbackable entry (timestamp, source commit, build log), and auto-deploys on git push. This is the "go back in time" capability.
- **Project isolation**: the rebuild is provisioned and deployed inside the dedicated `perplexica` Hetzner project, using `HETZNER_PERPLEXICA_PRODUCTION` for the production host and `HETZNER_PERPLEXICA_KEY` for staging — never co-mingled with the `byoa` box.
- **Proxy/TLS becomes path-aware**: TLS is provided by Caddy in the bare-compose fallback path, or by Coolify's managed proxy (Traefik) when deployed via Coolify — the `deploy/docker-compose.yml` Caddy service is dropped in the Coolify variant.
- **Documented, reachable control plane**: the README documents the Coolify dashboard URL + login, the live application URL(s), and the history/rollback procedure, so any deployed state can be located and reverted without tribal knowledge.
- **Optional visual timeline**: a CI step may screenshot each deploy into a committed gallery for a literal record of every deployed state.

## Capabilities

### Modified Capabilities
- `self-host-hetzner`: gains a Coolify-based, rollbackable deployment history; provisioning is scoped to the dedicated `perplexica` project with its own tokens; the reverse-proxy/TLS requirement becomes path-aware (Caddy for bare compose, Coolify's Traefik for the Coolify path).

## Impact

- `deploy/`: a Coolify-oriented compose variant (or documented use of `deploy/docker-compose.yml` with the Caddy service disabled), `deploy/README.md` gains the Coolify runbook, `deploy/scripts/provision.sh` extends to open port 8000 and bootstrap Coolify.
- `README.md`: new "Coolify Deployment" subsection under Deployment & Infrastructure — dashboard URL, app URL, rollback steps.
- Hetzner: a new host in the `perplexica` project (SSH key uploaded first — the project currently has zero); `byoa` project unchanged.
- DNS: interim subdomain for the rebuild while legacy holds `perplexica.stussysenik.com`; A-record cutover + legacy retirement at go-live.
- No application code or persisted-data changes; the app stack in `deploy/docker-compose.yml` is unchanged apart from the proxy layer.
