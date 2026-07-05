# Build context is the repo root:  docker compose -f deploy/docker-compose.yml build
# One image, two commands: web (reflex backend, static frontend baked into the
# image) and worker (python -m reflex_perplexica.workflows.worker).

# ── 1. Design system (pnpm workspace member, tsc build) ─────────────────────
# node:24 — pnpm 11.5.1 uses node:sqlite, absent before Node 22.5 (build failed on 20).
FROM node:24-alpine AS design-system
RUN npm install -g pnpm@11.5.1
WORKDIR /repo
COPY package.json pnpm-lock.yaml pnpm-workspace.yaml ./
COPY packages/design-system/package.json packages/design-system/
RUN pnpm install --frozen-lockfile --filter @reflex-perplexica/design-system
COPY packages/design-system packages/design-system
RUN pnpm --filter @reflex-perplexica/design-system run build

# ── 2. Python deps + frontend export ────────────────────────────────────────
FROM python:3.12-slim AS app-build
COPY --from=ghcr.io/astral-sh/uv:0.9 /uv /usr/local/bin/uv
# curl + unzip: reflex bootstraps bun during `reflex export` (build-time only).
RUN apt-get update \
    && apt-get install -y --no-install-recommends curl unzip \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev
COPY rxconfig.py reflex.lock ./
COPY assets assets
COPY reflex_perplexica reflex_perplexica
# Reflex wraps the design system as `file:../packages/design-system` — only
# package.json + dist are consumed (bun installs its deps from the registry).
COPY --from=design-system /repo/packages/design-system/package.json packages/design-system/package.json
COPY --from=design-system /repo/packages/design-system/dist packages/design-system/dist
ENV PATH="/app/.venv/bin:$PATH" \
    REFLEX_TELEMETRY_ENABLED=false \
    TELEMETRY_ENABLED=false
# Static client lands in .web/build/client; exported URLs point at localhost,
# which the Reflex frontend rewrites to the serving domain at runtime.
# The app validates Settings at import (llm_api_key is required); the frontend
# compile doesn't need a real key, so a placeholder scoped to THIS RUN satisfies
# validation without baking a secret into the image. Runtime env supplies the real key.
RUN LLM_API_KEY=build-only-placeholder reflex export --frontend-only --no-zip \
    && rm -rf .web/node_modules

# ── 3. Runtime ───────────────────────────────────────────────────────────────
FROM python:3.12-slim
RUN useradd --create-home app \
    # /srv seeds the frontend-static volume ownership on first mount.
    # -p: the slim base already ships /srv, so a bare mkdir errors.
    && mkdir -p /srv && chown app:app /srv
WORKDIR /app
COPY --from=app-build --chown=app:app /app /app
ENV PATH="/app/.venv/bin:$PATH" \
    REFLEX_TELEMETRY_ENABLED=false \
    TELEMETRY_ENABLED=false \
    REFLEX_CHECK_LATEST_VERSION=false \
    REFLEX_ENV_MODE=prod
USER app
EXPOSE 8001
CMD ["reflex", "run", "--env", "prod", "--backend-only"]
