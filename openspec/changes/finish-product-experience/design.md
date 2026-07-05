# Design — finish-product-experience

## Context

FYOA is a Reflex (Python) rebuild of Perplexica: SurrealDB persistence, Temporal research workflows, a Carbon-skinned design system in `packages/design-system` (React, bound in `reflex_perplexica/design_system.py`). Streaming works by a background event (`ChatState.poll_workflow`) polling Temporal workflow queries every 250 ms and replacing `active_blocks` wholesale. There is no user auth of any kind. The executor of this change is expected to start cold: every decision needed for implementation is recorded here or in the delta specs; follow the existing file layout and idioms (wrapped Carbon primitives, semantic `--cds-*`-derived CSS variables, FSM-flavored state).

Reference inventory that informed the UX bar: assistant-ui, Vercel AI Elements/Streamdown (word reveal: fade/blur ~150 ms, zero DOM overhead post-stream; `smoothStream` ~10 ms/word cadence), `use-stick-to-bottom`, Perplexity Pro Search, and the Krehel/Kowalski motion school (enter = opacity + blur(4px) + translateY(8px), spring bounce 0 ≈ 450 ms; exits subtler; interactions < 300 ms; animate only transform/opacity/filter; high-frequency actions get near-zero motion).

## Goals / Non-Goals

**Goals:**
- Password-gate every route behind one shared secret with a designed `/login` front door.
- Make the streamed answer *feel* continuous and controllable: word reveal, scroll follow, stop, regenerate.
- Fix workflow identity so follow-up and regenerated turns actually run.
- Land the absorbed hardening items: palette browser-verify, PWA installability, CI + release.
- Keep every addition essentialist: no animation theater, no new dependencies unless listed here.

**Non-Goals:**
- Per-user accounts, registration, roles (the gate is deliberately single-secret).
- Hetzner provisioning / going live (ship-ready is the finish line).
- Playwright e2e suite (explicitly deferred; the old change archives with that task marked deferred).
- Edit-and-resubmit, branch navigation, queue-while-streaming, voice input.

## Decisions

### D1 — Gate: derived-token cookie, no session store
`config.py` gains `gate_password` from env `FYOA_GATE_PASSWORD` (empty ⇒ gate disabled, for dev/tests). A new `states/auth.py` `AuthState` holds `token: str = rx.Cookie("", name="fyoa_gate", max_age=60*60*24*30)`. Login submit compares `hmac.compare_digest(sha256(input), sha256(configured))`; on success sets the cookie to `HMAC_SHA256(key=gate_password, msg="fyoa-session-v1")` — a deterministic derived token, so verification is pure computation and there is no server-side session table. Rotating the password invalidates all sessions (acceptable). Route protection is an `on_load` guard (`AuthState.require_gate`) prepended to every page's `on_load` (including `/s/{slug}` shares and `/showcase`), redirecting unauthenticated visitors to `/login?next=<path>`; `/login` redirects authed visitors home. *Alternative rejected:* `reflex-local-auth` (multi-user machinery for a single-secret need).

### D2 — Login page is a designed moment
`pages/login.py`: full-viewport, centered column — FYOA wordmark, one password input, one submit. Silent-luxury restraint: generous whitespace, existing tokens only, no decoration. Wrong password: 300 ms horizontal shake on the card + error line in `--text-danger` under the field (`aria-live="polite"`), input keeps focus. Success: card fades/blurs out (~180 ms, exit subtler than enter) then `rx.redirect`. Page content enters with the standard enter recipe (D7), staggered ~100 ms wordmark → field → hint.

### D3 — Word reveal on the client, cadence decoupled from polling
Server polling stays at 250 ms (Temporal query cost); *feel* is fixed client-side. `packages/design-system` `CitedText` gains a `streaming?: boolean` prop. Internally a `useWordReveal(text, streaming)` hook: on text change, verify the previous text is a prefix of the new (append-only assumption; on mismatch, hard-swap without animation); split the appended tail into words; commit them to the rendered text at a fixed cadence (~30 ms/word timer, flush-all on stream end) so one 250 ms lump reads as continuous. Each newly committed word mounts wrapped in a span animated `opacity 0→1, filter blur(4px)→blur(0), translateY(2px)→0, 150 ms ease-out`; on `animationend` (and whenever `streaming` flips false) spans are promoted back into plain text nodes — **zero animation DOM remains after the stream**. Citation chips (`[n]`) keep working mid-stream because tokenization happens after commit, inside the existing CitedText pipeline. Persisted turns render exactly as today (`streaming` absent ⇒ hook inert). Respect `prefers-reduced-motion`: commit instantly, no spans.

### D4 — Stick-to-bottom: own the chat scroll container
New design-system component `StickToBottom` (wraps children in the scrollable region on `/c/*`): tracks "stuck" state; while stuck, a `ResizeObserver` on the content keeps the view pinned (smooth `scrollTo` with `behavior:"smooth"`, instant under reduced motion); any user-initiated upward scroll (wheel deltaY < 0, touchmove, scrollbar drag — detected by comparing scroll direction against programmatic scrolls) unsticks; returning to within ~24 px of the bottom re-sticks. When unstuck AND streaming, a floating scroll-to-bottom button (circular, `arrow-down` icon, layered shadow) fades in bottom-center above the composer; clicking re-sticks. Bound as `ds.stick_to_bottom(...)` and used in `pages/chat.py` (the thread column becomes the scroll container instead of the shell's `main`). *Alternative rejected:* vendoring `use-stick-to-bottom` (new dependency for behavior we need ~80 lines of).

### D5 — Stop is a workflow signal, not Temporal cancellation
`ResearchWorkflow` gains a `stop` signal setting an internal flag; the workflow checks the flag between activities and, when set, skips remaining stages and exits through its **normal completion path** with whatever blocks exist (progress event label "Stopped"). This reuses persistence and the `completed` event, and avoids cancellation-shielding complexity. Granularity is the activity boundary — a long synthesis activity finishes its current chunk before stopping; acceptable, documented. `ChatState.stop_generation` sends the signal and optimistically sets `streaming=False` gating further sends. Composer: while `ChatState.streaming` (on `/c/*`) or submit-in-flight, the send button becomes Stop (`square` icon) via an animated swap (D7 icon-swap recipe); wired to `stop_generation`.

### D6 — Per-turn workflow identity + regenerate
Workflow ID becomes `research-{chat_id}-{user_message_id}-a{attempt}` (attempt defaults 0, stored in `ChatState`). `poll_workflow` derives the ID from the last user message; the existing "already registered" pre-check now correctly reattaches after refresh mid-turn, and follow-ups get fresh workflows (**this fixes the current bug where follow-ups query the completed `research-{chat_id}` workflow and never start**). Regenerate: action-bar button (visible on the last assistant turn, disabled while streaming) → `ChatState.regenerate` removes the last assistant message (`chats_repo` gains `remove_last_assistant_message(chat_id)`), increments attempt, and re-enters `poll_workflow`. TTL/history of abandoned attempt workflows is left to Temporal retention (no cleanup needed).

### D7 — One motion vocabulary, defined once
Add to the design-system CSS (and expose as utility classes):
- **Enter** `.fyoa-enter`: `opacity 0→1, filter blur(4px)→0, translateY(8px)→0`, 450 ms, `cubic-bezier(0.25, 0.46, 0.45, 0.94)`, `animation-fill-mode: both`. Stagger via `--fyoa-enter-delay` custom property (messages/cards/chips: 60–100 ms steps, capped at ~6 items).
- **Exit**: opacity + blur only, ~180 ms (never compete with enters).
- **Icon swap** (Send↔Stop, Copy↔Check): cross-fade both icons stacked in a grid cell, `opacity + scale(0.8→1) + blur(4px→0)`, 180 ms; state-driven by a `data-state` attribute, CSS transitions only (interruptible).
- **Frequency rule**: submit/send gets *no* entrance animation on the user bubble beyond instant render + enter on the *answer* container; hovers 150 ms.
- **Applied to**: message mount, source cards (staggered), suggestion chips (staggered), scroll-to-bottom button, login card. Detail passes: `font-variant-numeric: tabular-nums` on the ETA/elapsed labels; `text-wrap: pretty` on answer paragraphs, `balance` on headings; card shadow token `0 0 0 1px rgba(0,0,0,.06), 0 1px 2px -1px rgba(0,0,0,.06), 0 2px 4px rgba(0,0,0,.04)` (slightly darker on hover). Everything inside `@media (prefers-reduced-motion: no-preference)`; reduced motion ⇒ opacity-only, near-instant.

### D8 — Multiline composer
New design-system `ComposerInput` (auto-grow `<textarea>`, 1→8 rows then internal scroll, Enter submits / Shift+Enter newline, `disabled` and `busy` visual states, ARIA labelled) replacing `ds.text_input` inside `components/composer.py`. Keeps the 100 ms debounce pattern (grow locally, sync value at debounce boundary). *Alternative rejected:* extending `text_input` with a `multiline` flag (key handling and growth make it a different component; SRP).

### D9 — Absorbed hardening items follow the old change's design
PWA (icons via existing `scripts/gen_icons.py`, SW v2 versioned caches / stale-while-revalidate statics / network-first navigations + offline fallback, `viewport-fit=cover` + safe-area) and CI/release (`.github/workflows/ci.yml` running `pnpm check` + ruff + mypy + pytest unit/integration; `release.yml` with semantic-release off the existing `.releaserc.json`; conventional commits from this change onward) implement exactly as specified in `openspec/changes/add-command-workspace-and-hardening/` tasks 3.x/9.x and its design.md. Palette task 2.3 is now browser verification only (already mounted in `components/shell.py`). The old change is archived with task 8.1 (Playwright) marked **deferred** — amend its tasks.md accordingly before archiving.

## Risks / Trade-offs

- [Signal-based stop only halts at activity boundaries] → acceptable for portfolio use; label the progress step "Stopping…" immediately on click so the UI acknowledges intent within one poll cycle.
- [Append-only assumption in word reveal] → guarded: prefix mismatch falls back to instant swap; worst case is one un-animated repaint.
- [Derived-token gate is shared-secret, not per-user] → deliberate scope; token in a cookie (not query/localStorage), `hmac.compare_digest` everywhere, no secret ever rendered client-side.
- [Cookie present but password rotated] → verification recomputes the HMAC from current password; stale cookies simply fail closed to `/login`.
- [Client-side smoothing adds a timer per streaming turn] → single `setInterval` per active CitedText, cleared on unmount/stream end; animates only transform/opacity/filter.
- [No e2e in CI] → known, deferred by decision; CI still gates lint/type/unit/integration.

## Migration Plan

No data migration. New required prod env var `FYOA_GATE_PASSWORD` (add to `deploy/docker-compose.yml` env passthrough and `deploy/README.md`). Dev/tests run gate-disabled when the var is unset. Rollback = revert; cookie is ignored once the guard is gone.

## Open Questions

None — all product decisions were resolved in the planning interview (single gate; designed login; all six streaming gaps with essentialist execution; PWA + CI in scope; e2e deferred; no deployment).
