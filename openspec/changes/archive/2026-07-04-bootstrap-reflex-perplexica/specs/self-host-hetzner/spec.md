## ADDED Requirements

### Requirement: One-command compose bring-up

The full stack SHALL be defined in a single docker-compose configuration — Reflex web,
Temporal worker, Temporal server, Postgres, SearxNG, and Caddy — and SHALL start with one
command after environment variables are populated.

#### Scenario: Fresh host bring-up

- **WHEN** an operator populates `.env` and runs `docker compose up -d` on a fresh host
- **THEN** all services start, schemas initialize, and the app becomes reachable without
  further manual steps

#### Scenario: Missing required env fails fast

- **WHEN** a required secret (e.g., LLM API key) is absent at bring-up
- **THEN** the affected service fails fast with a clear message rather than starting in a
  broken state

### Requirement: Automatic TLS via reverse proxy

Caddy SHALL reverse-proxy the Reflex app and obtain and renew TLS certificates
automatically for the configured domain.

#### Scenario: HTTPS is served

- **WHEN** the configured domain resolves to the host and the stack is running
- **THEN** the app is served over HTTPS with a valid, auto-provisioned certificate

### Requirement: Persistent data across redeploys

Application and Temporal data SHALL be stored in named volumes so that redeploying the
application images preserves the research record and workflow history.

#### Scenario: Redeploy preserves data

- **WHEN** the operator pulls new images and recreates the app containers
- **THEN** existing chats, messages, and workflow history remain intact

### Requirement: Reproducible configuration

Deployment SHALL be driven entirely by version-controlled compose and config files plus
an `.env` from a documented template, with no undocumented manual host mutation
required.

#### Scenario: Documented template covers all required config

- **WHEN** an operator follows the `.env.example` template and deployment doc
- **THEN** they can bring up a working instance without discovering additional required
  settings by trial and error
