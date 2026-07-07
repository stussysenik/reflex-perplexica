"""Reflex Perplexica (FYOA) — app entrypoint and route registration.

A Carbon-skinned rebuild of the reference FYOA layout: a responsive shell (desktop
sidebar / mobile bottom tabs) wrapping the Search, Discover, Library, and Settings
surfaces, plus a standalone shared-answer page.
"""

from typing import Any

import reflex as rx
from fastapi import FastAPI, File, UploadFile

from reflex_perplexica.observability import init_tracing
from reflex_perplexica.pages import (
    chat,
    discover,
    graph,
    home,
    library,
    login,
    settings,
    shared,
    showcase,
)
from reflex_perplexica.pages.graph import GraphState
from reflex_perplexica.states.auth import AuthState
from reflex_perplexica.states.chat import ChatState
from reflex_perplexica.states.library import LibraryState
from reflex_perplexica.states.search import SearchState
from reflex_perplexica.states.settings import SettingsState

# Custom backend routes (uploads) ride on the Reflex backend via api_transformer.
api = FastAPI()

app = rx.App(
    api_transformer=api,
    stylesheets=["/app.css"],
    head_components=[
        rx.el.link(rel="manifest", href="/manifest.webmanifest"),
        rx.el.link(rel="apple-touch-icon", href="/icons/apple-touch-icon.png"),
        rx.el.meta(name="theme-color", content="#0f62fe"),
        # Last viewport meta wins: extend Reflex's default with viewport-fit so
        # safe-area env() insets resolve on notched devices.
        rx.el.meta(
            name="viewport", content="width=device-width, initial-scale=1, viewport-fit=cover"
        ),
        rx.el.script(
            """
            if ('serviceWorker' in navigator) {
                var isDev = ['localhost', '127.0.0.1', '[::1]', ''].includes(location.hostname);
                if (isDev) {
                    // The PWA cache is a dev hazard: it serves a stale hashed app shell
                    // and route manifest, so HMR keeps throwing "No module update found
                    // for route ..." against routes that no longer exist. Unregistering
                    // alone is not enough — a tab already controlled by the stale SW
                    // keeps serving its cached manifest until it reloads. So purge, then
                    // if this tab is under SW control, reload ONCE to escape it.
                    Promise.all([
                        navigator.serviceWorker.getRegistrations().then((regs) => Promise.all(regs.map((r) => r.unregister()))),
                        window.caches ? caches.keys().then((keys) => Promise.all(keys.map((k) => caches.delete(k)))) : Promise.resolve(),
                    ]).then(() => {
                        if (navigator.serviceWorker.controller && !sessionStorage.getItem('sw-dev-purged')) {
                            sessionStorage.setItem('sw-dev-purged', '1');
                            location.reload();
                        }
                    });
                } else {
                    window.addEventListener('load', () => {
                        navigator.serviceWorker.register('/sw.js').then((reg) => {
                            console.log('SW registered:', reg);
                        }).catch((err) => {
                            console.error('SW reg error:', err);
                        });
                    });
                }
            }
            document.addEventListener('keydown', (e) => {
                if (e.key === '/' && document.activeElement && document.activeElement.tagName !== 'INPUT' && document.activeElement.tagName !== 'TEXTAREA') {
                    e.preventDefault();
                    var composer = document.getElementById('composer-input');
                    if (composer) composer.focus();
                }
            });
            """
        ),
    ],
)


async def upload_file_endpoint(chat_id: str, file: UploadFile = File(...)) -> dict[str, Any]:  # noqa: B008
    """FastAPI endpoint to handle file uploads, parsing, and embedding ingestion."""
    from reflex_perplexica.brain.providers.uploads import ingest_file

    content = await file.read()
    upload = await ingest_file(
        chat_id=chat_id,
        filename=file.filename or "unknown",
        mime=file.content_type or "application/octet-stream",
        content=content,
    )
    return {
        "status": "success",
        "upload_id": upload.id,
        "file_status": upload.status.value,
        "error": upload.error,
    }


api.post("/api/upload/{chat_id}")(upload_file_endpoint)


async def _init_tracing_task() -> None:
    """Backend-startup tracing init — deliberately not at import time, so
    `reflex export` (Docker build, no secrets) can import this module."""
    init_tracing()


app.register_lifespan_task(_init_tracing_task)

# Single registration point — pages carry no @rx.page decorators, so `on_load`
# here is authoritative (a duplicate registration would silently drop it). Every
# product page prepends `AuthState.require_gate`, so an unauthenticated visitor is
# bounced to /login (preserving the requested path) before the page's own loader.
app.add_page(
    home,
    route="/",
    title="FYOA — Find Your Own Answer",
    on_load=[AuthState.require_gate, SearchState.on_load],
)
app.add_page(
    chat,
    route="/c/[chat_id]",
    title="Chat · FYOA",
    on_load=[AuthState.require_gate, ChatState.on_load],
)
app.add_page(discover, route="/discover", title="Discover · FYOA", on_load=AuthState.require_gate)
app.add_page(
    library,
    route="/library",
    title="Library · FYOA",
    on_load=[AuthState.require_gate, LibraryState.on_load],
)
app.add_page(
    graph,
    route="/graph",
    title="Graph · FYOA",
    on_load=[AuthState.require_gate, GraphState.on_load],
)
app.add_page(
    settings,
    route="/settings",
    title="Settings · FYOA",
    on_load=[AuthState.require_gate, SettingsState.on_load],
)
app.add_page(shared, route="/s/[slug]", title="Shared · FYOA", on_load=AuthState.require_gate)
app.add_page(
    showcase, route="/showcase", title="Design system · FYOA", on_load=AuthState.require_gate
)
# The gate's own door — already-authed visitors skip the form.
app.add_page(login, route="/login", title="Sign in · FYOA", on_load=AuthState.redirect_if_verified)
