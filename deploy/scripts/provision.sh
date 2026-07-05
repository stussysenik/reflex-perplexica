#!/usr/bin/env bash
# Idempotent Hetzner provisioning: server (cx32, ubuntu-24.04, fsn1) + firewall
# (inbound 22/80/443 + 8000 for the Coolify dashboard), docker via cloud-init.
# Requires the hcloud CLI and a perplexica-project token in the environment
# (source .env.local first): HETZNER_PERPLEXICA_PRODUCTION for production, or
# HETZNER_PERPLEXICA_KEY for staging. The token is never committed or printed.
set -euo pipefail

SERVER_NAME="${SERVER_NAME:-reflex-perplexica}"
FIREWALL_NAME="${FIREWALL_NAME:-reflex-perplexica}"
SERVER_TYPE="${SERVER_TYPE:-cx33}"  # cx32 retired; cx33 = 4 vCPU / 8 GB Intel-shared successor
IMAGE="ubuntu-24.04"
LOCATION="fsn1"

# Prefer the production token; fall back to the staging token. Both live in the
# perplexica Hetzner project family — never the byoa token.
PERPLEXICA_TOKEN="${HETZNER_PERPLEXICA_PRODUCTION:-${HETZNER_PERPLEXICA_KEY:-}}"
if [[ -z "$PERPLEXICA_TOKEN" ]]; then
  echo "error: no perplexica token set. Source .env.local first, e.g." >&2
  echo "  set -a; . .env.local; set +a; deploy/scripts/provision.sh" >&2
  echo "  (needs HETZNER_PERPLEXICA_PRODUCTION or HETZNER_PERPLEXICA_KEY)" >&2
  exit 1
fi
if ! command -v hcloud >/dev/null 2>&1; then
  echo "error: hcloud CLI not found — https://github.com/hetznercloud/cli" >&2
  exit 1
fi

export HCLOUD_TOKEN="$PERPLEXICA_TOKEN"

if hcloud firewall describe "$FIREWALL_NAME" >/dev/null 2>&1; then
  echo "firewall $FIREWALL_NAME exists"
else
  hcloud firewall create --name "$FIREWALL_NAME"
  hcloud firewall add-rule "$FIREWALL_NAME" --direction in --protocol tcp --port 22 --source-ips 0.0.0.0/0 --source-ips ::/0 --description ssh
  hcloud firewall add-rule "$FIREWALL_NAME" --direction in --protocol tcp --port 80 --source-ips 0.0.0.0/0 --source-ips ::/0 --description http
  hcloud firewall add-rule "$FIREWALL_NAME" --direction in --protocol tcp --port 443 --source-ips 0.0.0.0/0 --source-ips ::/0 --description https
  hcloud firewall add-rule "$FIREWALL_NAME" --direction in --protocol udp --port 443 --source-ips 0.0.0.0/0 --source-ips ::/0 --description http3
  hcloud firewall add-rule "$FIREWALL_NAME" --direction in --protocol tcp --port 8000 --source-ips 0.0.0.0/0 --source-ips ::/0 --description coolify-dashboard
fi

# Attach every SSH key in the project; without one Hetzner emails a root password.
ssh_key_args=()
while IFS= read -r key; do
  if [[ -n "$key" ]]; then
    ssh_key_args+=(--ssh-key "$key")
  fi
done < <(hcloud ssh-key list --output noheader --output columns=name)
if [[ ${#ssh_key_args[@]} -eq 0 ]]; then
  echo "warning: no SSH keys in the Hetzner project — root password will be emailed" >&2
fi

if hcloud server describe "$SERVER_NAME" >/dev/null 2>&1; then
  echo "server $SERVER_NAME exists"
  # apply-to-resource is not idempotent; tolerate only the already-applied error.
  if ! out=$(hcloud firewall apply-to-resource "$FIREWALL_NAME" --type server --server "$SERVER_NAME" 2>&1); then
    if [[ "$out" != *"already applied"* ]]; then
      echo "$out" >&2
      exit 1
    fi
  fi
else
  user_data=$(mktemp)
  trap 'rm -f "$user_data"' EXIT
  cat >"$user_data" <<'EOF'
#cloud-config
package_update: true
runcmd:
  - curl -fsSL https://get.docker.com | sh
  - mkdir -p /opt/reflex-perplexica
EOF
  hcloud server create \
    --name "$SERVER_NAME" \
    --type "$SERVER_TYPE" \
    --image "$IMAGE" \
    --location "$LOCATION" \
    --firewall "$FIREWALL_NAME" \
    --user-data-from-file "$user_data" \
    ${ssh_key_args[@]+"${ssh_key_args[@]}"}
fi

server_ip=$(hcloud server ip "$SERVER_NAME")
cat <<EOF
server: $SERVER_NAME  ip: $server_ip

Next steps:
  1. DNS: point your APP_DOMAIN A record at $server_ip
  2. Copy the repo to the host (cloud-init installs docker + /opt/reflex-perplexica):
       rsync -a --exclude node_modules --exclude .venv --exclude .web . root@$server_ip:/opt/reflex-perplexica/
  3. On the host: cp /opt/reflex-perplexica/deploy/.env.example /opt/reflex-perplexica/deploy/.env
     and fill in the secrets.
  4. docker compose -f /opt/reflex-perplexica/deploy/docker-compose.yml up -d --build
EOF
