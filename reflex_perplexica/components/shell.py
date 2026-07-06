"""The FYOA app shell — a Carbon-skinned rebuild of the reference layout.

Desktop: a persistent 240px left sidebar (brand + primary nav + settings/theme)
beside the content. Mobile: a top header plus a fixed bottom tab bar. Active nav is
marked with a sliding-pill surface (`.fyoa-navitem` in `assets/app.css`) and the
correct `aria-current`. Theme switching swaps the Carbon zone class on the root, so
every `--cds-*` token — and thus every semantic alias — re-resolves for dark mode.
"""

from __future__ import annotations

import reflex as rx

from reflex_perplexica import design_system as ds
from reflex_perplexica.states.shell import UIState

# (route, label, lucide icon) — mirrors the reference's Search / Discover / Library.
_NAV: list[tuple[str, str, str]] = [
    ("/", "Search", "search"),
    ("/discover", "Discover", "compass"),
    ("/library", "Library", "library"),
    ("/graph", "Graph", "network"),
]


def _brand(class_name: str = "") -> rx.Component:
    """FYOA wordmark. Navigates home (which resets the chat on the home page)."""
    return rx.link(
        "FYOA",
        href="/",
        aria_label="FYOA — Find Your Own Answer (start new search)",
        class_name=(
            "text-xl font-semibold tracking-tight no-underline "
            "hover:opacity-70 transition-opacity duration-150 " + class_name
        ),
        color="var(--text-primary)",
    )


def _nav_row(
    href: str,
    label: str,
    icon: str,
    *,
    icon_size: int = 18,
    extra_class: str = "",
) -> rx.Component:
    active = UIState.current_path == href
    return rx.link(
        rx.icon(icon, size=icon_size),
        rx.text(label, class_name="text-sm font-medium"),
        href=href,
        class_name="fyoa-navitem flex items-center gap-3 px-3 py-2.5 rounded-lg " + extra_class,
        custom_attrs={"data-active": rx.cond(active, "true", "false")},
        aria_current=rx.cond(active, "page", ""),
        color=rx.cond(active, "var(--text-accent)", "var(--text-secondary)"),
        text_decoration="none",
        _hover={"color": "var(--text-accent)"},
    )


def _theme_toggle(*, compact: bool = False) -> rx.Component:
    icon = rx.color_mode_cond(light=rx.icon("moon", size=18), dark=rx.icon("sun", size=18))
    if compact:
        return rx.box(
            icon,
            on_click=rx.toggle_color_mode,
            aria_label="Toggle color mode",
            role="button",
            tab_index=0,
            class_name="fyoa-navitem flex items-center justify-center w-10 h-10 "
            "rounded-lg cursor-pointer",
            color="var(--text-muted)",
            _hover={"color": "var(--text-accent)"},
        )
    return rx.box(
        icon,
        rx.text(
            rx.color_mode_cond(light="Dark Mode", dark="Light Mode"),
            class_name="text-sm",
        ),
        on_click=rx.toggle_color_mode,
        role="button",
        tab_index=0,
        aria_label="Toggle color mode",
        class_name="fyoa-navitem flex items-center gap-3 px-3 py-2.5 rounded-lg "
        "cursor-pointer w-full",
        color="var(--text-muted)",
        _hover={"color": "var(--text-accent)"},
    )


def _settings_row(*, compact: bool = False) -> rx.Component:
    active = UIState.current_path == "/settings"
    if compact:
        return rx.link(
            rx.icon("settings", size=18),
            href="/settings",
            aria_label="Settings",
            aria_current=rx.cond(active, "page", ""),
            custom_attrs={"data-active": rx.cond(active, "true", "false")},
            class_name="fyoa-navitem flex items-center justify-center w-10 h-10 rounded-lg",
            color=rx.cond(active, "var(--text-accent)", "var(--text-muted)"),
            text_decoration="none",
            _hover={"color": "var(--text-accent)"},
        )
    return _nav_row("/settings", "Settings", "settings", extra_class="w-full")


def _sidebar() -> rx.Component:
    return rx.box(
        rx.box(_brand(), class_name="p-4"),
        rx.el.nav(
            *[_nav_row(h, label, i, extra_class="w-full") for h, label, i in _NAV],
            aria_label="Main navigation",
            class_name="flex-1 px-3 space-y-1",
        ),
        rx.box(
            _settings_row(),
            _theme_toggle(),
            class_name="p-3 space-y-1",
            border_top="1px solid var(--border-default)",
        ),
        class_name="hidden lg:flex flex-col",
        border_right="1px solid var(--border-default)",
    )


def _mobile_header() -> rx.Component:
    return rx.box(
        _brand(),
        rx.box(
            _settings_row(compact=True),
            _theme_toggle(compact=True),
            class_name="flex items-center gap-1",
        ),
        class_name="lg:hidden flex items-center justify-between px-4 py-3",
        border_bottom="1px solid var(--border-default)",
    )


def _bottom_nav() -> rx.Component:
    return rx.el.nav(
        rx.box(
            *[
                _nav_row(h, label, i, icon_size=22, extra_class="flex-col !gap-1 min-w-[72px]")
                for h, label, i in _NAV
            ],
            class_name="flex items-center justify-around h-16 px-2",
        ),
        aria_label="Mobile navigation",
        class_name="fixed bottom-0 left-0 right-0 z-40 lg:hidden",
        border_top="1px solid var(--border-default)",
        background="var(--surface-primary)",
        padding_bottom="env(safe-area-inset-bottom)",
    )


def app_shell(*children: rx.Component) -> rx.Component:
    """Wrap page content in the responsive FYOA frame + Carbon theme zone."""
    return rx.box(
        rx.el.a(
            "Skip to content",
            href="#main-content",
            class_name="sr-only focus:not-sr-only focus:absolute focus:z-50 "
            "focus:top-2 focus:left-2 focus:px-4 focus:py-2 focus:rounded-lg",
            background="var(--surface-whisper)",
            color="var(--text-accent)",
        ),
        rx.box(
            _sidebar(),
            rx.el.main(
                _mobile_header(),
                rx.box(
                    *children,
                    id="main-content",
                    class_name="fyoa-scroll flex-1 flex flex-col min-h-0 "
                    "overflow-y-auto pb-16 lg:pb-0",
                ),
                class_name="flex flex-col min-w-0 min-h-0",
            ),
            class_name="flex-1 min-h-0 grid grid-cols-1 lg:grid-cols-[240px_1fr] overflow-hidden",
        ),
        _bottom_nav(),
        ds.command_palette(
            open=UIState.palette_open,
            commands=UIState.palette_commands,
            on_open=UIState.open_palette,
            on_close=UIState.close_palette,
            on_select=UIState.execute_command,
        ),
        class_name=rx.color_mode_cond(
            light="fyoa-shell cds--g10 flex flex-col h-dvh",
            dark="fyoa-shell cds--g100 flex flex-col h-dvh",
        ),
    )
