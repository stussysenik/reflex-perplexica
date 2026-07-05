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
