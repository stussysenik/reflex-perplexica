# Add Hosting Topology & Capacity Model

## Why

The operator keeps re-deriving the same infrastructure questions on every deploy — "do I need a new Hetzner project?", "a new server?", "which box does this app go on?", "how much am I paying and is it right-sized?" — because the layering is tribal knowledge, not written down. That produced two concrete, verifiable mistakes:

- **Over-provisioning by accident.** The `byoa` host runs on `cpx22` (2 vCPU / 4 GB) at **€22.99/mo** to serve one light API — while the `perplexica` host runs `cx33` (4 vCPU / 8 GB, *double* the machine) for **€8.99/mo**. `cpx22` is simply a badly-priced type; the box is paying 2.5× for half the hardware.
- **Stale facts in `add-coolify-deployment`.** That change refers to `HETZNER_PERPLEXICA_PRODUCTION` as "the production host" and treats the `perplexica` project as empty-and-to-be-provisioned. Both are now false: `HETZNER_PERPLEXICA_PRODUCTION` is a Hetzner Cloud **API token** for the perplexica project (verified — it lists the running server), **not** a host address and **not** a Coolify login; and the host `46.224.15.228` (`cx33`) already exists and already runs Coolify 4.1.2 with an admin registered (dashboard answers on `/login`, not `/register`).

The root cause is the absence of a written topology + capacity contract. This change makes the hosting model explicit so new apps ship as Coolify projects on existing boxes — no new Hetzner project, no new server — until a box's RAM is genuinely full, and it fixes the one real cost leak with a zero-migration in-place rescale.

## What Changes

- **Topology is documented, not tribal.** Four layers, named and bounded: *Hetzner project* (billing/isolation silo for VMs) → *server* (a VM) → *Coolify* (one install per box, one root admin, but manages servers from **any** Hetzner project via SSH) → *Coolify project* (a free, unlimited folder of apps). Shipping an app requires only a new Coolify project on an existing server.
- **RAM-bound capacity budget.** Each box gets a documented per-box capacity budget (overhead + per-service RAM estimates) so "how many more apps fit" is a lookup, not a guess. On the current two 8 GB boxes: the 7-service perplexica stack plus roughly **15–25 additional light apps** combined, before any new server is needed.
- **Right-sizing guidance.** Match box to workload: the perplexica 7-service stack (Temporal + 2 DBs + SearxNG + Reflex web/worker + edge) wants 8 GB (`cx33`); a light single-service app wants ~2 GB but rides the cheapest **in-place-rescalable** type given its disk floor.
- **In-place rescale honoring the disk-shrink rule.** Hetzner rescaling can never shrink a disk, so the cheapest-eligible target is the cheapest x86 type whose disk ≥ the current disk. Concrete fix: rescale `byoa` `cpx22 → cx33` in place (disk stays 80 GB, one reboot, **saves €14/mo**, doubles CPU+RAM, no data migration).
- **Credential/host-address semantics corrected.** Both `HETZNER_*_KEY` and `HETZNER_*_PRODUCTION` are Hetzner Cloud **API tokens** for their project (verified — both list the same server); neither is a host IP nor a Coolify login. Host IPs are discovered from the Hetzner API, never hardcoded or conflated with a token. This retires the stale reference carried by `add-coolify-deployment`.

## Capabilities

### Modified Capabilities
- `self-host-hetzner`: gains an explicit multi-tenant topology model, a RAM-bound per-box capacity budget with right-sizing guidance, an in-place rescaling rule (with the `byoa` cost fix), and correct credential/host-address semantics. No change to the existing provisioning, TLS, compose, or data requirements — this change is purely additive around them.

## Impact

- **Hetzner (`byoa` project):** one in-place server rescale `cpx22 → cx33` via the Hetzner API (power off → rescale, disk unchanged → power on). ~1–2 min downtime for the app on `byoa`; billing drops €22.99 → €8.99/mo. No change to the `perplexica` box.
- **`deploy/`:** `deploy/README.md` gains a "Hosting topology & capacity" section (the four layers, the capacity budget table, the right-sizing + rescale procedure). `deploy/scripts/` may gain a small read-only `capacity.sh`/`rescale.sh` helper (Hetzner API), never embedding tokens.
- **`openspec`:** corrects the stale `HETZNER_PERPLEXICA_PRODUCTION`/empty-project references so the two changes agree at archive time.
- **No application code or persisted-data changes.**
