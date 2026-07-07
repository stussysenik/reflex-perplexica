# self-host-hetzner (delta: hosting topology & capacity)

## ADDED Requirements

### Requirement: Coolify is the single multi-tenant control plane across Hetzner projects

A single Coolify install SHALL be able to manage servers attached from any Hetzner project (or provider) via SSH, and new applications SHALL be shippable as Coolify projects on an existing server without creating a new Hetzner project or a new server. Hetzner projects SHALL be treated as billing/isolation silos only, never as a per-application requirement.

#### Scenario: Ship a new app without new infrastructure

- **WHEN** an operator wants to deploy an additional application and an existing server has free RAM
- **THEN** they create a new Coolify project (a free, unlimited folder) on that server and deploy into it, without provisioning a new Hetzner project or VM

#### Scenario: One dashboard spans projects

- **WHEN** servers live in different Hetzner projects (e.g. `byoa` and `perplexica`)
- **THEN** they can be attached to and operated from one Coolify dashboard with one root admin, and the Hetzner-project boundary affects only billing/isolation, not manageability

### Requirement: RAM-bound per-box capacity budget

Each server SHALL have a documented capacity budget expressed as base overhead plus per-service RAM estimates, and application density SHALL be planned against remaining RAM rather than any Coolify project count, since Coolify projects are unlimited and free. A box SHALL NOT be packed beyond roughly 85% of its RAM without confirming real usage via server metrics.

#### Scenario: Answer "how many more apps fit" by lookup

- **WHEN** an operator asks whether another app fits on a given box
- **THEN** they subtract the documented overhead and running-service estimates from the box RAM and place the app only if the remaining headroom covers its estimate

#### Scenario: Scale horizontally when a box fills

- **WHEN** a box crosses ~85% RAM utilization
- **THEN** a new server (in any Hetzner project) is attached to the same Coolify rather than growing that box indefinitely, keeping one admin and one control plane

### Requirement: Server type is right-sized to workload

Server type SHALL be matched to workload: the multi-service perplexica stack (Temporal, its PostgreSQL, SurrealDB, Reflex web and worker, SearxNG, and the edge proxy) SHALL run on an 8 GB-class host, and a light single-service application SHALL be placed on the cheapest host type that satisfies its disk floor rather than an arbitrarily large or mis-priced type.

#### Scenario: Heavy stack gets an 8 GB host

- **WHEN** the perplexica seven-service stack is deployed
- **THEN** it runs on an 8 GB-class host (e.g. `cx33`) that leaves working headroom for a handful of additional light apps

#### Scenario: Light app is not overpaid for

- **WHEN** a single light service is hosted
- **THEN** it runs on the cheapest eligible host type for its disk floor, not on a higher-priced type delivering fewer resources for more money

### Requirement: Cost-efficient in-place rescaling honoring the disk-shrink constraint

Right-sizing an existing host SHALL prefer an in-place Hetzner rescale over a rebuild, and because a Hetzner rescale can never shrink a disk, the chosen target SHALL be the cheapest x86 type whose disk is greater than or equal to the host's current disk. The `byoa` host SHALL be rescaled from `cpx22` to `cx33` in place — disk unchanged at 80 GB, a single reboot, no data migration — to stop overpaying (€22.99 → €8.99/mo) while doubling CPU and RAM.

#### Scenario: byoa rescaled in place with no data loss

- **WHEN** the operator rescales `byoa` `cpx22 → cx33` via the Hetzner API (power off, rescale with disk unchanged, power on)
- **THEN** the host returns with 4 vCPU / 8 GB, the app's data and volumes are intact, and the monthly price drops to €8.99

#### Scenario: Disk-shrink rescale is not attempted

- **WHEN** a proposed target type has a smaller disk than the current host
- **THEN** it is rejected as an in-place option and a rebuild-and-migrate path is required instead, rather than attempting an impossible in-place shrink

### Requirement: Credential and host-address semantics are explicit

Deployment credentials SHALL be interpreted by an explicit convention: both `HETZNER_<PROJECT>_KEY` and `HETZNER_<PROJECT>_PRODUCTION` are Hetzner Cloud API tokens for that project (the `_PRODUCTION` suffix denotes a token instance/scope, not a different credential type), and neither is a hostname, IP, or Coolify dashboard login. Host addresses SHALL be discovered from the Hetzner Cloud API at run time and never hardcoded or conflated with a token, and the identity of any credential SHALL be verified against its API before it is relied upon rather than inferred from its name.

#### Scenario: PRODUCTION token is used as a Hetzner API token, not a host or a Coolify login

- **WHEN** an operator or script needs the production host address
- **THEN** it is read from the Hetzner Cloud API using either project token, and no `HETZNER_<PROJECT>_PRODUCTION` value is treated as a hostname or as the Coolify dashboard password

#### Scenario: Credential identity is verified, not guessed

- **WHEN** the type of a credential (Hetzner token vs Coolify login vs host address) is uncertain
- **THEN** it is tested against the relevant API (a `200` from the Hetzner Cloud API confirms a Hetzner token) before any claim about it is written into docs, specs, or memory

#### Scenario: No token is mistaken for an address

- **WHEN** deployment docs or scripts reference a production host
- **THEN** they reference an API-discovered IP, and no `HETZNER_*_PRODUCTION` value is written where a hostname/IP is expected
