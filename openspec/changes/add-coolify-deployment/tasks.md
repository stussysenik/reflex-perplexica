# Tasks — add-coolify-deployment

Read `design.md` first (decisions D1–D6). Work top-to-bottom; groups are dependency-ordered. Verify each task with command output or a browser observation before checking it off (binary truth), not "looks right".

## 1. Provision the perplexica-project host (D2)

- [ ] 1.1 Upload an SSH key to the `perplexica` Hetzner project (currently 0 keys) via the Hetzner API using `HETZNER_PERPLEXICA_PRODUCTION`; verify it lists back. Without this, provisioning falls back to an emailed root password
- [ ] 1.2 Extend `deploy/scripts/provision.sh` to target the `perplexica` project token and open the firewall for SSH/HTTP/HTTPS **plus 8000** (Coolify dashboard); run it → a cx32 ubuntu-24.04 host exists, idempotently. Verify: `curl` the host, firewall rules list correct
- [ ] 1.3 Install Coolify on the host (official install script) and confirm the dashboard answers on `http://<host-ip>:8000/login`. Verify: HTTP 200/302 to `/login`, Coolify branding present

## 2. Deploy the app under Coolify (D1, D3)

- [ ] 2.1 Produce the Coolify variant of the stack: `deploy/docker-compose.yml` with the Caddy service dropped (Traefik fronts it), or a `deploy/docker-compose.coolify.yml`. Verify: no service binds host 80/443 except Coolify's proxy
- [ ] 2.2 Create a Coolify **Docker Compose** application pointing at the repo + compose file; set env (LLM keys, `FYOA_GATE_PASSWORD`, domain) in Coolify's env UI (never in the repo). Verify: first deploy goes green, app reachable on the interim subdomain over HTTPS
- [ ] 2.3 Connect the GitHub repo so pushes to the deploy branch auto-build a new release. Verify: a test commit produces a new deployment entry

## 3. Prove the "go back in time" capability (D5)

- [ ] 3.1 Confirm the Deployments list records each release with timestamp + source commit + build log. Verify: at least two distinct releases listed
- [ ] 3.2 Roll back to a prior release from the Coolify UI and confirm the live app serves the older state; roll forward again. Verify: observed content change on rollback and restore

## 4. Domain cutover + legacy retirement (D4)

- [ ] 4.1 Re-point `perplexica.stussysenik.com` A-record → the perplexica-project host IP; Coolify issues TLS for it. Verify: HTTPS on the apex domain serves the rebuild
- [ ] 4.2 Retire the legacy perplexica Coolify app on the `byoa` box so `byoa` hosts only byoa (legacy image retained for reversibility). Verify: legacy app stopped; byoa app unaffected

## 5. Documentation + spec sync

- [ ] 5.1 README "Coolify Deployment" subsection: dashboard URL + login, live app URL, and the view-history / roll-back steps, so any deployed state is locatable and revertible. Verify: a fresh reader can reach Coolify and perform a rollback from the README alone
- [ ] 5.2 `deploy/README.md`: add the Coolify runbook (provision → install → app → env → deploy → rollback) alongside the existing bare-compose fallback
- [ ] 5.3 (Optional, D6) CI Playwright screenshot-per-deploy committed to a `deploys/` gallery for a literal visual timeline
- [ ] 5.4 `openspec validate add-coolify-deployment --strict --no-interactive` passes; archive this change and sync the `self-host-hetzner` spec
