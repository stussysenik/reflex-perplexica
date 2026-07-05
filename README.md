# Reflex-Perplexica

AI search engine rebuilt on **Reflex (Python)** + **Temporal** + **DSPy / LangGraph**, wrapping a Carbon + CVA + XState React design system. Self-hosted on Hetzner.

---

## ⏱️ 1-Minute Quick Start

### Dev Environment Bring-Up
1. **Clone the Repo & Install Python Dependencies**:
   ```bash
   pnpm install
   uv venv
   source .venv/bin/activate
   uv pip install -e .
   ```
2. **Setup Dev Environment Variables**:
   Copy `.env.example` to `.env.local`:
   ```bash
   cp .env.example .env.local
   ```
   Add a valid `LLM_API_KEY` (e.g. Cerebras or OpenAI-compatible endpoint) to `.env.local`.

3. **Start Backing Services (Docker Compose)**:
   ```bash
   make deps
   ```
   *Spins up SurrealDB (`:8000`), Temporal (`:7233` & UI `:8080`), and SearxNG (`:8888`).*

4. **Launch Application & Worker**:
   ```bash
   make dev
   ```
   *Runs the Reflex App on `http://localhost:3000` and starts the Temporal worker.*

---

## ⏱️ 10-Minute Walkthrough: Running and Testing

### E2E and Unit Tests
Validate that everything is green before editing code:
```bash
# Run unit tests
uv run pytest -v

# Run browser E2E tests (Playwright)
pnpm exec playwright test
```

### Credentials & Security Settings
- **LLM / Embeddings:** Configuration is managed via `.env.local` or environment variables mapping to `reflex_perplexica/config.py`.
- **Temporal UI:** Accessible at `http://localhost:8080` to inspect search workflow traces and state machines.
- **SurrealDB Console:** Accessible at `http://localhost:8000` (User/Password: `root/root`).
- **Access Gate:** Set `FYOA_GATE_PASSWORD` in your env file to restrict access to the application using a centralized login barrier page.

---

## 🚀 Beyond (Deployment & Hetzner Infrastructure)

### Coolify Deployment (recommended — history & rollback)

Deployment runs through **Coolify**, a self-hosted PaaS that keeps every release as a rollbackable entry — this is the "go back in time to any deployed state" control plane. It wraps the same `deploy/docker-compose.yml` stack (Coolify's Traefik provides TLS in place of the compose Caddy).

**Where to reach it**

| Piece | URL | Notes |
|-------|-----|-------|
| Coolify dashboard (rebuild) | `http://<PERPLEXICA_HOST_IP>:8000` | In the **`perplexica`** Hetzner project. Provisioned with `HETZNER_PERPLEXICA_PRODUCTION`; fill in the IP after `provision.sh`. |
| Live app | `https://perplexica.stussysenik.com` | After DNS cutover; interim `https://v2.perplexica.stussysenik.com` while the legacy app still holds the apex. |
| Reference instance (legacy) | `http://178.105.136.131:8000` | Existing Coolify on the **`byoa`** project — hosts the *old* perplexica. Leave alone; do **not** deploy the rebuild here. |

> **Project isolation:** the rebuild lives only in the `perplexica` Hetzner project. `byoa` is byoa — untouched.

**Deploy (one-time)**
1. Provision a host in the `perplexica` project and install Coolify (`deploy/scripts/provision.sh`, then Coolify's install script). Upload an SSH key to the project first — it currently has none.
2. In Coolify: create a **Docker Compose** application pointing at this repo + `deploy/docker-compose.yml`; set env (LLM keys, `FYOA_GATE_PASSWORD`, domain) in Coolify's env UI (never in the repo); connect the GitHub repo for push-to-deploy.

**Go back in time (view history / roll back)**
- Open the Coolify dashboard → your application → **Deployments**: every release is listed with its commit, timestamp, and build log.
- To restore a past state, select that release → **Rollback**; to return, redeploy the latest. Coolify retains each image, so both directions are near-instant.

> _Status: the `perplexica`-project host is not yet provisioned — the `byoa` instance above is the existing reference. Full runbook lives in `deploy/README.md`; the durable capability is specified in `openspec/specs/self-host-hetzner`._

### Bare-Compose Fallback (no Coolify)
1. **Provision Virtual Machines**:
   ```bash
   set -a; . .env.local; set +a
   deploy/scripts/provision.sh
   ```
2. **Configure Host Environment**:
   SSH into the server, clone the repo, and set up variables:
   ```bash
   cp deploy/.env.example deploy/.env
   ```
3. **Bring Up Production Stack**:
   ```bash
   docker compose -f deploy/docker-compose.yml up -d --build
   ```
   *Launches Caddy (acting as reverse proxy with auto-renewing TLS certificate), SurrealDB, Temporal, SearXNG, and the Reflex production server.*

---

## 🛠️ Browser Testing with DevTools MCP

To inspect, debug, and run browser-facing tests directly through an agent interface:
1. Make sure the local DevTools server is enabled in your Claude Code config (`~/.config/claude/config.json` or project `.mcp.json`):
   ```json
   {
     "mcpServers": {
       "chrome-devtools": {
         "command": "npx",
         "args": ["@anthropic/chrome-devtools-mcp@latest"]
       }
     }
   }
   ```
2. Use tools like `screenshot` to verify layout rendering, `console-logs` to catch uncaught exceptions/errors, or `dom-inspection` to trace structural rendering issues in real-time.
