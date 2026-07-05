"""Typed application configuration.

Single source of truth for every environment-driven setting. `Settings` is a
`pydantic-settings` model: required fields have no default, so a missing secret
(e.g. `LLM_API_KEY`) raises a `ValidationError` at first access — fail-fast, not a
service that limps up in a broken state.

Loaded from the process environment, then `.env.local` (developer machine), then
`.env` (the runtime file on the deployed host). Hetzner API tokens are read from
`.env.local` by the provisioning script only and are deliberately NOT modelled
here — they never reach the running app.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Environment contract for the app (web + worker share this)."""

    model_config = SettingsConfigDict(
        env_file=(".env", ".env.local"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
        populate_by_name=True,  # let the FYOA_GATE_PASSWORD alias resolve from env
    )

    # ── LLM provider (OpenAI-compatible: NVIDIA NIM, GLM Modal, etc.) ──────────
    llm_api_key: str = Field(..., description="Required — bring-up fails without it.")
    llm_base_url: str = "https://api.us-west-2.modal.direct/v1"
    llm_model: str = "zai-org/GLM-5.1-FP8"
    embedding_base_url: str = ""  # defaults to llm_base_url when blank
    embedding_api_key: str = ""  # defaults to llm_api_key when blank
    embedding_model: str = "nvidia/nv-embedqa-e5-v5"
    embedding_dim: int = 1024

    # ── Instant lane (Cerebras — latency-critical calls; optional) ────────────
    cerebras_api_key: str = ""
    instant_model: str = "zai-glm-4.7"
    instant_base_url: str = "https://api.cerebras.ai/v1"

    # ── SurrealDB (sovereign application record) ──────────────────────────────
    surreal_url: str = "ws://localhost:8000/rpc"
    surreal_user: str = "root"
    surreal_pass: str = "root"
    surreal_namespace: str = "perplexica"
    surreal_database: str = "perplexica"

    # ── Temporal (durable orchestration; internal history only) ───────────────
    temporal_host: str = "localhost:7233"
    temporal_namespace: str = "default"
    temporal_task_queue: str = "research"

    # ── Search backend ────────────────────────────────────────────────────────
    searxng_url: str = "http://localhost:8888"

    # ── Observability (optional — tracing degrades to logging when absent) ────
    langsmith_tracing: bool = False
    langsmith_api_key: str = ""
    langsmith_project: str = "reflex-perplexica"
    langfuse_host: str = ""
    langfuse_public_key: str = ""
    langfuse_secret_key: str = ""

    # ── Access gate (single shared password; empty ⇒ gate disabled) ───────────
    gate_password: str = Field(default="", alias="FYOA_GATE_PASSWORD")

    # ── Deployment ────────────────────────────────────────────────────────────
    app_domain: str = ""

    @property
    def gate_enabled(self) -> bool:
        """The route gate only engages once a password is configured, so dev and
        tests run unauthenticated."""
        return bool(self.gate_password)

    @property
    def resolved_embedding_base_url(self) -> str:
        return self.embedding_base_url or self.llm_base_url

    @property
    def resolved_embedding_api_key(self) -> str:
        return self.embedding_api_key or self.llm_api_key

    @property
    def instant_enabled(self) -> bool:
        return bool(self.cerebras_api_key)

    @property
    def langfuse_enabled(self) -> bool:
        return bool(self.langfuse_public_key and self.langfuse_secret_key)

    @property
    def langsmith_enabled(self) -> bool:
        return bool(self.langsmith_tracing and self.langsmith_api_key)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Process-wide singleton. First call validates the environment (fail-fast)."""
    return Settings()  # type: ignore[call-arg]  # required fields come from env
