# Deploy — self-hosted on Hetzner

Caddy (auto-TLS) serves the exported Reflex frontend and proxies the backend;
`web` and `worker` run from one image; all app data lives in SurrealDB
(temporal-postgres holds Temporal's workflow history only).

## 1. Provision

```sh
set -a; . .env.local; set +a        # provides HETZNER_PERPLEXICA_KEY
deploy/scripts/provision.sh
```

Idempotent: cx32 / ubuntu-24.04 / fsn1, firewall inbound 22/80/443, docker via
cloud-init. Prints the server IP.

## 2. DNS

Point the `APP_DOMAIN` A record at the server IP. Caddy provisions and renews
the certificate automatically once the stack is up.

## 3. Configure

On the host (repo at `/opt/reflex-perplexica`):

```sh
cp deploy/.env.example deploy/.env    # fill in APP_DOMAIN, LLM_API_KEY, secrets
```

Set `FYOA_GATE_PASSWORD` to put the whole app behind a single shared password
(the `/login` gate); leave it empty to run open. Rotating it immediately signs
out every existing session (tokens are derived from the password, not stored).

## 4. Up

```sh
docker compose -f deploy/docker-compose.yml up -d --build
```

Redeploy: `git pull && docker compose -f deploy/docker-compose.yml up -d --build`
— named volumes preserve SurrealDB, Temporal history, and certificates.

## Backup / restore (SurrealDB)

```sh
set -a; . deploy/.env; set +a
docker compose -f deploy/docker-compose.yml exec surrealdb \
  /surreal export --endpoint http://localhost:8000 -u "$SURREAL_USER" -p "$SURREAL_PASS" \
  --ns perplexica --db perplexica /data/backup.surql
docker compose -f deploy/docker-compose.yml cp surrealdb:/data/backup.surql ./backup.surql
```

Restore onto a fresh volume:

```sh
docker compose -f deploy/docker-compose.yml cp ./backup.surql surrealdb:/data/backup.surql
docker compose -f deploy/docker-compose.yml exec surrealdb \
  /surreal import --endpoint http://localhost:8000 -u "$SURREAL_USER" -p "$SURREAL_PASS" \
  --ns perplexica --db perplexica /data/backup.surql
```

## Coolify on Oracle Cloud "Always Free" ($0/mo)

The same Coolify stack (`docker-compose.coolify.yml` + `Caddyfile.coolify`) runs
for free-forever on an Oracle Cloud **Ampere A1** VM. This replaces the €8/mo
Hetzner box; everything transfers except provisioning (Oracle has no `hcloud`).

**Prereq — the build must succeed first.** `deploy/Dockerfile` has 3 fixes already
applied (mkdir -p /srv, node:24, build-only `LLM_API_KEY`), but the frontend export
still fails until the design-system's `@carbon/styles` CSS resolves at bundle time
(`.web/node_modules`) — an app-level WIP item, unrelated to the host.

### 1. Launch the VM (Oracle console — ~10 min, you do this)
- Create the account; **choose the home region deliberately** (fixed at signup) —
  pick a *less busy* one, free ARM capacity is scarce in popular regions.
- Compute → Instances → Create. Shape: **VM.Standard.A1.Flex**, **4 OCPU / 24 GB**
  (all within Always Free). Image: **Ubuntu 24.04 (aarch64)**. Boot volume ≤ 200 GB.
- SSH keys: paste `~/.ssh/perplexica_prod.pub` (already generated).
- If you hit *"Out of host capacity"*, retry (script the create, or switch AD/region).

### 2. Open the network (both layers — Oracle blocks by default)
- **VCN security list** (or an NSG on the instance): add ingress rules for TCP
  **22, 80, 443, 8000** from `0.0.0.0/0`.
- **Instance iptables** — Oracle's Ubuntu image ships restrictive rules; on the box:
  ```sh
  for p in 80 443 8000; do sudo iptables -I INPUT -p tcp --dport $p -j ACCEPT; done
  sudo netfilter-persistent save
  ```

### 3. Install Coolify (ARM-native) + deploy
```sh
ssh -i ~/.ssh/perplexica_prod ubuntu@<ORACLE_IP>
curl -fsSL https://get.docker.com | sudo sh
curl -fsSL https://cdn.coollabs.io/coolify/install.sh | sudo bash
```
Then in Coolify (`http://<ORACLE_IP>:8000`): register admin → new **Docker Compose**
app on `deploy/docker-compose.coolify.yml` → expose service **`caddy`** port **80**,
set the FQDN → set env (`LLM_API_KEY` req'd, `SURREAL_PASS`, `TEMPORAL_DB_PASSWORD`,
`SEARXNG_SECRET`) → connect GitHub for push-deploy → Deploy.

> **ARM caveat:** all base images are multi-arch and your image builds natively on
> the A1; the only risk is an x86-only Python wheel, which surfaces on first build.

### 4. Retire the Hetzner box (stops the €8/mo)
```sh
set -a; . .env.local; set +a
HCLOUD_TOKEN="$HETZNER_PERPLEXICA_PRODUCTION" hcloud server delete reflex-perplexica
```
Do this only *after* Oracle serves the app, so a failed capacity grab doesn't leave
you with nothing.
