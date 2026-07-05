"""Single-secret access gate (D1, D2).

No user accounts and no server-side session store: the session is a cookie holding
a token *deterministically derived* from the configured password, so verification is
pure recomputation. Rotating ``FYOA_GATE_PASSWORD`` invalidates every outstanding
cookie at once. When no password is configured the gate is disabled, so development
and tests run unauthenticated.
"""

from __future__ import annotations

import asyncio
import hashlib
import hmac
from typing import Any

import reflex as rx

from reflex_perplexica.config import get_settings

# Fixed context string mixed into the derived token — versioned so the token shape
# can change in future without colliding with old cookies.
_SESSION_CONTEXT = b"fyoa-session-v1"

# Exit/shake timings (seconds) — mirror the CSS in assets/app.css (D2/D7).
_EXIT_SECONDS = 0.18
_SHAKE_SECONDS = 0.3


def derive_token(password: str) -> str:
    """The session token for a given password: HMAC-SHA256(key=password, msg=ctx)."""
    return hmac.new(password.encode(), _SESSION_CONTEXT, hashlib.sha256).hexdigest()


def password_matches(candidate: str, configured: str) -> bool:
    """Constant-time password check over sha256 digests (never compares raw strings)."""
    return hmac.compare_digest(
        hashlib.sha256(candidate.encode()).digest(),
        hashlib.sha256(configured.encode()).digest(),
    )


class AuthState(rx.State):
    """Gate session + login-page interaction state."""

    token: str = rx.Cookie("", name="fyoa_gate", max_age=60 * 60 * 24 * 30)  # 30 days

    # Login-page UI state (see pages/login.py).
    error: str = ""
    shaking: bool = False
    exiting: bool = False

    @rx.var
    def verified(self) -> bool:
        """True when the gate is disabled, or the cookie token matches the token
        derived from the *current* password (stale cookies fail closed)."""
        settings = get_settings()
        if not settings.gate_enabled:
            return True
        if not self.token:
            return False
        return hmac.compare_digest(self.token, derive_token(settings.gate_password))

    @rx.event
    def require_gate(self) -> Any | None:
        """on_load guard: bounce unauthenticated visitors to /login, preserving the
        originally requested path so login can return them there."""
        if self.verified:
            return None
        next_path = self.router.page.raw_path or "/"
        return rx.redirect(f"/login?next={next_path}")

    @rx.event
    def redirect_if_verified(self) -> Any | None:
        """on_load guard for /login itself: an already-authed visitor never sees the
        form."""
        if self.verified:
            return rx.redirect("/")
        return None

    @rx.event
    async def submit(self, form_data: dict[str, Any]) -> Any:
        """Validate the password; on success mint the derived-token cookie and exit
        with a brief transition, on failure shake and announce an error in place."""
        settings = get_settings()
        password = form_data.get("password", "")

        if not settings.gate_enabled or password_matches(password, settings.gate_password):
            if settings.gate_enabled:
                self.token = derive_token(settings.gate_password)
            self.error = ""
            self.exiting = True
            yield  # flush the exit state so the card animates out
            await asyncio.sleep(_EXIT_SECONDS)
            next_path = self.router.page.params.get("next", "/") or "/"
            yield rx.redirect(next_path)
            return

        self.error = "Incorrect password."
        self.shaking = True
        yield  # flush shake + error so the live region announces and the card shakes
        await asyncio.sleep(_SHAKE_SECONDS)
        self.shaking = False
