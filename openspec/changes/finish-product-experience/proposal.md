# Finish Product Experience

## Why

FYOA's core is built — durable research workflows, cited answers, library, deploy artifacts — but the experience is not finish-line: the app has zero access control (anyone reaching the box burns LLM tokens), streamed answers render in 250 ms polling lumps with no scroll management and no way to stop or regenerate a turn, follow-up turns reuse a completed Temporal workflow ID and never start fresh research, and the motion/detail layer that separates "works" from "portfolio-grade" is absent. This change drives the product to ship-ready for its slot on stussysenik.com/works.

## What Changes

- **Access gate**: a single shared-password gate (env-configured, hashed comparison) in front of every route, with a designed full-viewport `/login` page — on-brand, one polished failure/success micro-interaction — since it is the first frame every portfolio visitor sees.
- **Streaming turn experience**: word-by-word blur/fade text reveal that tears down after the stream ends; stick-to-bottom scrolling that unlocks on user scroll-up with a floating scroll-to-bottom affordance; a Stop control (animated Send↔Stop morph) that cancels the running workflow and keeps partial output; Regenerate in the action bar; multiline auto-grow composer (Enter submits, Shift+Enter newline).
- **Motion pass** (Krehel/Kowalski school): enter animations for messages, source cards, and suggestion chips (opacity + blur + 8 px rise, spring, no bounce, staggered); Copy↔Check icon swaps; `tabular-nums` on ETA/counters; `text-wrap: pretty` on answers; layered shadows on cards; reduced-motion respected everywhere.
- **Correctness fix**: per-turn Temporal workflow IDs so follow-up and regenerated turns actually run (**fixes** the fixed `research-{chat_id}` ID collision).
- **Absorbed from `add-command-workspace-and-hardening`** (its open tasks move here; that change is archived with its Playwright task explicitly deferred): command-palette browser verification, PWA icon set + service worker v2 + safe-area insets, CI pipeline + semantic-release.

## Capabilities

### New Capabilities
- `access-gate`: shared-password authentication gate — login page, session persistence, route protection.

### Modified Capabilities
- `product-surface`: streaming turn lifecycle gains smooth text reveal, scroll behavior, stop/regenerate controls, multiline composer, and motion standards.
- `search-orchestration`: workflow identity becomes per-turn; workflows become cancellable with partial-output persistence.
- `design-system`: library gains stream-reveal text animation, scroll-anchor, and auto-grow composer primitives.

## Impact

- `reflex_perplexica/`: new `pages/login.py` + `states/auth.py`; edits to `states/chat.py` (per-turn IDs, stop, regenerate), `states/search.py`, `components/{composer,thread,action_bar}.py`, `reflex_perplexica.py` (route guard), `config.py` (gate password setting).
- `packages/design-system/`: new React components (StreamText reveal, ScrollAnchor, Composer textarea), motion tokens in CSS; bindings in `design_system.py`.
- `reflex_perplexica/workflows/`: cancellation handling in `research.py`; no schema/DB changes.
- New: `.github/workflows/{ci,release}.yml`, `.releaserc.json` wiring, PWA icons + service worker under `assets/`.
- No breaking changes to persisted data; `FYOA_GATE_PASSWORD` (or equivalent) becomes a required production env var.
