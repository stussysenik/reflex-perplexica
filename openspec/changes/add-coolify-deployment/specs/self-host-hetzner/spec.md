# self-host-hetzner Delta

## ADDED Requirements

### Requirement: Rollbackable deployment history via a Coolify control plane
Deployment SHALL be orchestrated by a Coolify control plane that records each release as an immutable, individually rollbackable entry carrying its timestamp, source commit, and build log, so any previously deployed state can be inspected and restored in a single action; pushes to the deploy branch SHALL produce new tracked releases automatically.

#### Scenario: History lists every deployment

- **WHEN** an operator opens the application's Deployments view in Coolify
- **THEN** every release is listed with its timestamp, source commit, and build log

#### Scenario: One action returns to a prior deployed state

- **WHEN** an operator selects a previous release and triggers rollback
- **THEN** the live application serves that earlier state, and rolling forward again restores the latest release

#### Scenario: Git push produces a tracked release

- **WHEN** a commit lands on the configured deploy branch
- **THEN** Coolify builds and deploys it as a new history entry without manual steps

### Requirement: Deployment isolated to the dedicated perplexica project
The Reflex rebuild SHALL be provisioned and deployed within the dedicated `perplexica` Hetzner Cloud project — production on the host created with `HETZNER_PERPLEXICA_PRODUCTION`, staging with `HETZNER_PERPLEXICA_KEY` — and SHALL NOT be co-located with, or share resources with, the `byoa` project's Coolify host that runs the legacy perplexica.

#### Scenario: Production host lives in the perplexica project

- **WHEN** the account's projects are inspected after provisioning
- **THEN** the rebuild's production host exists in the `perplexica` project and the `byoa` project's server set is unchanged

#### Scenario: Legacy and rebuild stay separate

- **WHEN** the rebuild is deployed
- **THEN** it runs on the perplexica-project host and does not modify the legacy perplexica app on the `byoa` box

### Requirement: Documented, reachable deployment control plane
The deployment's control plane and live surface SHALL be documented in the README — the Coolify dashboard URL and login, the live application URL(s), and the procedure to view deployment history and roll back — so any deployed state can be located and reverted without undocumented knowledge.

#### Scenario: Operator reaches the control plane from the docs

- **WHEN** an operator follows the README deployment section
- **THEN** they reach the Coolify dashboard and the live application URL without discovering either by trial and error

#### Scenario: Rollback is documented

- **WHEN** an operator needs to return to a prior deployed state
- **THEN** the README describes the exact steps to view history and roll back in Coolify

## MODIFIED Requirements

### Requirement: Scripted Hetzner provisioning with protected tokens
Provisioning of the Hetzner host SHALL be scripted against the Hetzner Cloud API using the `perplexica`-project tokens from the untracked `.env.local` (`HETZNER_PERPLEXICA_PRODUCTION` for production, `HETZNER_PERPLEXICA_KEY` for staging), SHALL ensure an SSH key is present in the project before creating the host (so access is key-based, not an emailed password), SHALL open the firewall for SSH/HTTP/HTTPS and the Coolify dashboard port, and SHALL bootstrap Coolify; API tokens SHALL never appear in images, compose files, or committed code.

#### Scenario: Provision from a clean checkout

- **WHEN** an operator with `.env.local` runs the provisioning script
- **THEN** an SSH key is ensured in the `perplexica` project, and the server, firewall (SSH/HTTP/HTTPS + Coolify port), and Coolify bootstrap are ensured idempotently via the Hetzner API

#### Scenario: Tokens stay out of the repo

- **WHEN** the repository and built images are scanned
- **THEN** no Hetzner API token is present in any committed file or image layer

### Requirement: Automatic TLS via reverse proxy
A reverse proxy SHALL obtain and renew TLS certificates automatically for the configured domain: Caddy in the bare-compose fallback path, or Coolify's managed proxy (Traefik) when the stack is deployed via Coolify; exactly one proxy SHALL bind the host's HTTP/HTTPS ports so the two paths never conflict.

#### Scenario: HTTPS is served

- **WHEN** the configured domain resolves to the host and the stack is running
- **THEN** the app is served over HTTPS with a valid, auto-provisioned certificate

#### Scenario: Only one proxy owns the edge

- **WHEN** the stack is deployed via Coolify
- **THEN** Coolify's Traefik owns ports 80/443 and the in-compose Caddy service is absent, so no two proxies contend for the edge
