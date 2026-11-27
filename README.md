# Reflex-Perplexica

A self-hosted AI search engine with workflows you can inspect and releases you can roll back.

**Reviewed 2026-11-27** · 2026-07-01 → 2026-07-07 · 13 commits

- **What it is** — A Reflex, Temporal and DSPy/LangGraph search app wearing a Carbon, CVA and XState React design system.
- **Focus** — Making a research pipeline inspectable instead of a black-box demo.
- **Learning outcome** — Run SurrealDB, Temporal and SearxNG locally, then ship through a control plane that keeps every release.
- **Innovation** — Search runs as Temporal workflows whose traces are readable at :8080, while the React design system is wrapped rather than reimplemented in Python.
- **Build** — 6 days, 13 commits

## Screenshots / evidence

No captured visual surface — vendored library logos and doc thumbnails are the only images; no app capture is committed.

## Run

```bash
pnpm install
uv venv
source .venv/bin/activate
uv pip install -e .
cp .env.example .env.local
make deps
make dev
uv run pytest -v
pnpm exec playwright test
```

## Details

- `make deps` starts SurrealDB on :8000, Temporal on :7233 with UI on :8080, and SearxNG on :8888.
- Coolify is the recommended deploy path: each release stays as a rollbackable image in the `perplexica` Hetzner project; the `byoa` instance is reference only.
- `FYOA_GATE_PASSWORD` turns on a centralized login barrier; the bare-compose fallback fronts everything with Caddy for auto-renewing TLS.
