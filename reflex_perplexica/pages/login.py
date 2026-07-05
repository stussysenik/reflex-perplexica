"""The access gate's front door (D2).

A full-viewport, on-brand entrance — wordmark, one password field, one submit —
that stages in on mount, shakes + announces on a wrong password, and fades out on
success before redirecting. All motion lives in `assets/app.css` behind
`prefers-reduced-motion`; the Python here is structure + state binding only.
"""

from __future__ import annotations

import reflex as rx

from reflex_perplexica.states.auth import AuthState


def _delay(ms: int) -> dict[str, str]:
    """Per-child entrance stagger via the shared enter-delay custom property."""
    return {"--fyoa-enter-delay": f"{ms}ms"}


def login() -> rx.Component:
    return rx.box(
        rx.el.div(
            rx.el.h1("FYOA", class_name="fyoa-login__wordmark", style=_delay(0)),
            rx.form(
                rx.el.input(
                    type="password",
                    name="password",
                    placeholder="Password",
                    auto_focus=True,
                    required=True,
                    aria_label="Access password",
                    auto_complete="current-password",
                    class_name="fyoa-login__input",
                ),
                # Live region is always present so screen readers announce the change.
                rx.el.div(
                    AuthState.error,
                    class_name="fyoa-login__error",
                    custom_attrs={"aria-live": "polite", "role": "status"},
                ),
                rx.el.button("Enter", type="submit", class_name="fyoa-login__submit"),
                on_submit=AuthState.submit,
                reset_on_submit=False,
                class_name="flex flex-col gap-3 w-full",
                style=_delay(100),
            ),
            rx.el.p(
                "Enter the shared password to continue.",
                class_name="fyoa-login__hint",
                style=_delay(200),
            ),
            class_name="fyoa-login__card",
            custom_attrs={
                "data-shake": rx.cond(AuthState.shaking, "true", "false"),
                "data-exiting": rx.cond(AuthState.exiting, "true", "false"),
            },
        ),
        class_name=rx.color_mode_cond(
            light="fyoa-login fyoa-shell cds--g10",
            dark="fyoa-login fyoa-shell cds--g100",
        ),
    )
