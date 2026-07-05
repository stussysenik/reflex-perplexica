# self-host-hetzner Specification

## Purpose
TBD - created by archiving change complete-perplexica-parity. Update Purpose after archive.
## Requirements
### Requirement: One-command compose bring-up with in-project SurrealDB

The full stack SHALL be defined in a single version-controlled docker-compose configuration — Caddy, Reflex web, Temporal worker, SurrealDB, Temporal server with its own scoped PostgreSQL, and SearxNG — and SHALL start with one command after environment variables are populated, with SurrealDB self-hosted inside this stack for both dev and prod.

#### Scenario: Fresh host bring-up

- **WHEN** an operator populates `.env` and runs `docker compose up -d` on a fresh host
- **THEN** all services start, SurrealDB and Temporal schemas initialize, and the app becomes reachable without further manual steps

#### Scenario: Dev services mirror prod

- **WHEN** a developer runs the dev compose file locally
- **THEN** SurrealDB, Temporal (with UI), and SearxNG run from the same pinned images the prod compose uses

#### Scenario: Missing required env fails fast

- **WHEN** a required secret (e.g., LLM API key) is absent at bring-up
- **THEN** the affected service fails fast with a clear message rather than starting in a broken state

### Requirement: Application data lives only in SurrealDB

Temporal's PostgreSQL SHALL hold only Temporal's internal workflow history; all application data (chats, messages, uploads, shares, mode config) SHALL reside in SurrealDB.

#### Scenario: Temporal database contains no app data

- **WHEN** the running system is inspected
- **THEN** no application table exists in the Temporal PostgreSQL and all repositories connect exclusively to SurrealDB

### Requirement: Automatic TLS via reverse proxy

Caddy SHALL reverse-proxy the Reflex app and obtain and renew TLS certificates automatically for the configured domain.

#### Scenario: HTTPS is served

- **WHEN** the configured domain resolves to the host and the stack is running
- **THEN** the app is served over HTTPS with a valid, auto-provisioned certificate

### Requirement: Scripted Hetzner provisioning with protected tokens

Provisioning of the Hetzner host SHALL be scripted against the Hetzner Cloud API using `HETZNER_PERPLEXICA_KEY` from the untracked `.env.local`, and API tokens SHALL never appear in images, compose files, or committed code.

#### Scenario: Provision from a clean checkout

- **WHEN** an operator with `.env.local` runs the provisioning script
- **THEN** the server, firewall (SSH/HTTP/HTTPS only), and deploy prerequisites are ensured idempotently via the Hetzner API

#### Scenario: Tokens stay out of the repo

- **WHEN** the repository and built images are scanned
- **THEN** no Hetzner API token is present in any committed file or image layer

### Requirement: Persistent data and backups across redeploys

SurrealDB, Temporal-PostgreSQL, and Caddy certificate data SHALL live in named volumes so redeploys preserve state, and a documented backup procedure SHALL produce a restorable SurrealDB export.

#### Scenario: Redeploy preserves data

- **WHEN** the operator pulls new images and recreates the app containers
- **THEN** existing chats, messages, uploads, and workflow history remain intact

#### Scenario: Backup restores the record

- **WHEN** the documented backup is taken and restored onto a fresh volume
- **THEN** the Library renders the same chats as before the restore

### Requirement: Reproducible configuration

Deployment SHALL be driven entirely by version-controlled compose and config files plus an `.env` from the documented `.env.example` template, with no undocumented manual host mutation required.

#### Scenario: Documented template covers all required config

- **WHEN** an operator follows `.env.example` and the deployment doc
- **THEN** they can bring up a working instance without discovering additional required settings by trial and error

