"""Reflex Perplexica (FYOA) — app entrypoint and route registration.

A Carbon-skinned rebuild of the reference FYOA layout: a responsive shell (desktop
sidebar / mobile bottom tabs) wrapping the Search, Discover, Library, and Settings
surfaces, plus a standalone shared-answer page.
"""

import reflex as rx

from reflex_perplexica.pages import discover, home, library, settings, shared, showcase

app = rx.App(stylesheets=["/app.css"])

app.add_page(home, route="/", title="FYOA — Find Your Own Answer")
app.add_page(discover, route="/discover", title="Discover · FYOA")
app.add_page(library, route="/library", title="Library · FYOA")
app.add_page(settings, route="/settings", title="Settings · FYOA")
app.add_page(shared, route="/s/[slug]", title="Shared · FYOA")
app.add_page(showcase, route="/showcase", title="Design system · FYOA")
