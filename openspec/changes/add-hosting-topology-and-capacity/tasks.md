# Tasks — add-hosting-topology-and-capacity

Read `design.md` first (D1–D6). Groups are dependency-ordered. Verify each task with command output (Hetzner API / `docker stats`) or a browser observation before checking it off — binary truth, not "looks right". Tokens come only from untracked `.env.local`; never commit them.

## 1. Right-size byoa (the cost fix, D4)

- [ ] 1.1 Snapshot the current `byoa` server facts via the Hetzner API (type, disk, volumes, primary IPs) so the rescale is reversible-by-record. Verify: printed `cpx22`, disk 80 GB, 0 volumes.
- [ ] 1.2 Confirm the in-place target is valid: `cx33` disk (80 GB) ≥ current disk (80 GB) and `cx33` is available at the host's location (`fsn1`). Verify: `server_types` API lists `cx33` at `fsn1`, disk 80.
- [ ] 1.3 **(Destructive — needs operator go + brief mymind-api downtime)** Rescale in place via Hetzner API: power off `byoa` → `POST /servers/{id}/actions/change_type` with `server_type=cx33`, `upgrade_disk=false` → power on. Verify: API reports `cx33`, host boots, mymind-api reachable again, price now €8.99/mo.
- [ ] 1.4 Post-rescale sanity: SSH/console shows 4 vCPU / 8 GB (`nproc`, `free -g`), and mymind-api serves a request. Verify: specs correct + one successful app request.

## 2. Deploy perplexica onto its existing box (unblocks the finish line)

- [ ] 2.1 Make the repo readable by Coolify: either `gh repo edit stussysenik/reflex-perplexica --visibility public` (secrets are gitignored/untracked) or install the Coolify GitHub App on the private repo. Verify: Coolify can list the repo.
- [ ] 2.2 In the perplexica box's Coolify (`http://46.224.15.228:8000`), create a **project → `perplexica`** and a **Docker Compose** resource at `deploy/docker-compose.coolify.yml`; set env from `.env.local` and FQDN `46.224.15.228.sslip.io`. Verify: first deploy goes green, app reachable over HTTPS. *(This is the same work as `add-coolify-deployment` task 2.2 — check both off together.)*

## 3. Document the model (D1–D5)

- [ ] 3.1 Add a "Hosting topology & capacity" section to `deploy/README.md`: the four-layer diagram (D1), the current inventory table (D2), the per-box RAM budget (D3), and the right-size/rescale procedure with the disk-shrink rule (D4). Verify: a fresh reader can answer "do I need a new server/project?" from the README alone.
- [ ] 3.2 Document the credential convention (D5): `HETZNER_*_KEY` = Cloud API token, `HETZNER_*_PRODUCTION` = Coolify login; host IPs come from the API. Verify: no doc/script uses a `*_PRODUCTION` value where an IP is expected.
- [ ] 3.3 (Optional) Add a read-only `deploy/scripts/capacity.sh` that prints each project's servers with type/price and a rescale-target suggestion (cheapest x86 type with disk ≥ current), sourcing tokens from `.env.local`. Verify: running it reproduces the D2 table and suggests `cx33` for `byoa`.

## 4. Reconcile & validate

- [ ] 4.1 Correct the stale `HETZNER_PERPLEXICA_PRODUCTION`/"empty perplexica project" references so `add-coolify-deployment` and this change agree (note it in that change's tasks; the host exists and runs Coolify, and the value is a login). Verify: no active change still calls `*_PRODUCTION` a host.
- [ ] 4.2 `openspec validate add-hosting-topology-and-capacity --strict --no-interactive` passes; on deploy, archive and sync the `self-host-hetzner` spec. Verify: validator exits 0.
