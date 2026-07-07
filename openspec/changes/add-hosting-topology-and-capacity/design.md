# Design — Hosting Topology & Capacity Model

## D1. The four layers (the mental model, made explicit)

```
Hetzner project      billing + API-token + isolation silo. Holds VMs. FREE to create.
  (byoa, perplexica,   Its ONLY job is to scope billing/blast-radius. NOT required per app.
   mit-ocw-reels, …)    Each has its own Cloud API token (HETZNER_<PROJECT>_KEY).
└─ Server (a VM)      the paid unit. ~€9/mo for cx33 (8 GB). This is the only thing
   │                    that costs money and the only thing RAM-limited.
   └─ Coolify         ONE install per box, ONE root admin. BUT a single Coolify can
      │                 attach servers from ANY Hetzner project (or any provider) over
      │                 SSH and manage them all from one dashboard.
      └─ Coolify       a folder grouping apps. FREE, UNLIMITED. This is what you create
         project        per app/feature. Never needs a new VM or Hetzner project.
         └─ Resource   the actual deployed stack (compose/app/db). RAM-bound.
```

**Consequence (the operator's recurring question, answered once):** to ship a new app you create a **Coolify project** on an existing server. You do **not** create a Hetzner project (that's billing) and you do **not** create a server (that's RAM) — until a box's RAM is full. Hetzner-project-per-app is a deliberate *isolation* choice (as `add-coolify-deployment` made for perplexica), never a technical requirement.

## D2. Current inventory (verified via Hetzner Cloud API, fsn1, net €/mo)

| Hetzner project | Server | Type | vCPU / RAM / disk | €/mo net | Coolify | Runs |
|---|---|---|---|---|---|---|
| byoa | byoa | `cpx22` | 2 / 4 GB / 80 GB | **22.99** | yes (`/login`) | mymind-api (+ legacy) |
| perplexica | reflex-perplexica @ `46.224.15.228` | `cx33` | 4 / 8 GB / 80 GB | **8.99** | yes (`/login`, admin set) | *empty — awaiting perplexica deploy* |

Other Hetzner projects (`mit-ocw-reels`, `fulala.cz`, `breakdex`, `expense-os`) hold **no servers** → €0. Total active spend: **€31.98/mo net (~€38.70 gross)**.

## D3. RAM-bound capacity budget (per 8 GB `cx33` box)

Density is governed by RAM, not by any Coolify limit. Working estimate:

| Item | ~RAM |
|---|---|
| OS + kernel | ~0.5 GB |
| Coolify agent + managed proxy (Traefik) | ~1.0 GB |
| **Overhead subtotal** | **~1.5 GB** |
| perplexica stack — Temporal | ~1.0 GB |
| perplexica stack — temporal-postgres | ~0.5 GB |
| perplexica stack — surrealdb | ~0.4 GB |
| perplexica stack — reflex web + worker | ~1.1 GB |
| perplexica stack — searxng + edge/caddy | ~0.4 GB |
| **perplexica stack subtotal** | **~3.4 GB** |
| light single-service app (API/site) | ~0.3–0.5 GB each |

**Headroom math (8 GB box):**
- perplexica box: 8 − 1.5 (overhead) − 3.4 (stack) ≈ **3 GB free → ~6–10 light apps.**
- byoa box (after rescale to `cx33`): 8 − 1.5 − ~0.5 (mymind-api) ≈ **6 GB free → ~12–15 light apps**, or one more medium stack + a few small.
- **Across both boxes today: ~15–25 more light apps before any new server is needed.** When a box crosses ~85% RAM, add a server (any Hetzner project) to the *same* Coolify — capacity scales horizontally, admin stays singular.

Coolify *projects* themselves are unlimited and free; the number above is **apps**, the thing that actually consumes memory.

## D4. Right-sizing & the in-place rescale rule

**Hard constraint (why naive "downsize" fails):** Hetzner rescale can grow a disk but **never shrink** it. A box on an 80 GB type therefore cannot move to a 40 GB type in place — that would require a rebuild+migrate. So the eligible in-place targets are exactly the types whose `disk ≥ current disk`.

**Rule:** to right-size a box, pick the **cheapest x86 type with `disk ≥ current disk`** and rescale in place (power off → rescale, `upgrade_disk=false` → power on). One reboot, no migration, data intact.

**Applied to `byoa` (`cpx22`, 80 GB, €22.99):** cheapest x86 type with disk ≥ 80 GB is **`cx33`** (4 vCPU / 8 GB / 80 GB, €8.99) — the same type the perplexica box already runs. Result: **+100% CPU, +100% RAM, −€14/mo**, one reboot. (Chasing a 40 GB type for another ~€2.50/mo would need a full rebuild+migrate of a *working* app — not worth the risk.)

**Alternative considered — consolidate onto one box (delete byoa):** would reach €8.99/mo total (−€22.99) but forces migrating the live mymind-api and merges blast radius + RAM pressure onto one box. Rejected as default: the in-place rescale captures ~60% of the saving for ~0% of the risk. Left available as a future option if cost pressure ever justifies it.

## D5. Credential & host-address hygiene (correcting stale facts)

- `HETZNER_<PROJECT>_KEY` and `HETZNER_<PROJECT>_PRODUCTION` = **both Hetzner Cloud API tokens** for that project (list/create/rescale servers). Verified this session: each lists the same `reflex-perplexica@46.224.15.228` server; the `_PRODUCTION` suffix denotes a token instance/scope, **not** a different credential *type*.
- Neither is a hostname/IP, and neither is the Coolify dashboard login (that is a separate secret the operator holds; `_PRODUCTION` returns 401 against the *Coolify* API precisely because it is a *Hetzner* token, not a Coolify one — the earlier "it's the Coolify password" inference was wrong).
- **Host IPs are discovered from the Hetzner API at run time**, never hardcoded and never conflated with a token. `add-coolify-deployment`'s "`HETZNER_PERPLEXICA_PRODUCTION` … production host" wording is corrected here and should be reconciled when that change archives.

## D6. Trade-offs & non-goals

- **Estimates, not guarantees.** The RAM table is a planning aid; real usage is confirmed by `docker stats` / Coolify's server metrics before packing a box past ~85%.
- **Not automating placement.** No scheduler/bin-packing — the operator reads the budget and chooses the box. Deliberately boring.
- **Isolation stays a choice.** This change does not force co-tenancy; it documents that co-tenancy is available and cheap, while per-box isolation (perplexica) remains valid where wanted.
