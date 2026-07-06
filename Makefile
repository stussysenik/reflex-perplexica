COMPOSE  := docker compose -f deploy/docker-compose.yml
DEPS     := surrealdb temporal temporal-postgres searxng
CEREBRAS := https://api.cerebras.ai/v1

.PHONY: dev deps worker app down stop models model

## dev: one command — backing services (Docker) + Temporal worker + Reflex app
dev: deps stop
	uv run python -m reflex_perplexica.workflows.worker & WORKER=$$!; \
	trap "kill $$WORKER 2>/dev/null" EXIT INT TERM; \
	uv run reflex run

## stop: free this project's stale Reflex process (backend/frontend ports)
stop:
	@pkill -f "$(PWD)/.venv/bin/reflex run" 2>/dev/null && echo "freed stale reflex" || true

## deps: start SurrealDB + Temporal + SearXNG in the background
deps:
	$(COMPOSE) up -d $(DEPS)

## worker: run just the Temporal worker (foreground)
worker:
	uv run python -m reflex_perplexica.workflows.worker

## app: run just the Reflex app (foreground)
app:
	uv run reflex run

## down: stop the backing services
down:
	$(COMPOSE) stop $(DEPS)

## models: list the models available on your Cerebras key
models:
	@set -a; . ./.env.local; set +a; \
	curl -s $(CEREBRAS)/models -H "Authorization: Bearer $${CEREBRAS_API_KEY:-$$LLM_API_KEY}" \
	  | uv run python -c "import sys,json; [print(' -', m['id']) for m in json.load(sys.stdin)['data']]"

## model: set the active (quality-lane) model — make model M=gemma-4-31b
model:
	@test -n "$(M)" || { echo "usage: make model M=<id>   (list: make models)"; exit 1; }
	@sed -i.bak 's|^LLM_MODEL=.*|LLM_MODEL=$(M)|' .env.local && rm -f .env.local.bak
	@echo "→ $$(grep '^LLM_MODEL=' .env.local)   (restart with: make dev)"
