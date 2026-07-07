# Design — Restore streaming progress and working citations

## Context

All streaming behavior is already built but invisible. The failure is a single
architectural gap: **the streaming surface is coupled to the message list.** The
active-turn UI lives inside `_assistant_message`, which only renders when an assistant
message is the last row in `ChatState.messages`. During a turn that row is the *user*
message, so the streaming branch — and the `progress_timeline` nested inside it — never
mounts. The finished answer only appears when `messages` is refreshed from the DB on
completion, producing the observed "blank, then a sudden full answer" behavior.

`finish-product-experience` (in flight) specifies the per-word reveal cadence and the
`CitedText` component implements it; this change does not touch that. It supplies the
missing *host* and the immediate/staged feedback, and repairs citation refocus.

## Decisions

### 1. Decouple the streaming surface from `messages` (root fix)

Add a standalone `active_turn()` component rendered in `pages/chat.py` between
`message_thread()` and `error_card()`, gated purely on `ChatState.streaming`. It hosts,
from the `active_*` vars: the progress timeline, `blocks_list(..., streaming=True)`, the
sources panel, and the live action bar. On completion `streaming` flips false, the
surface unmounts, and the persisted assistant turn (now in `messages`) renders the
completed path — a clean handoff with no double-render.

**Alternative rejected — optimistic assistant placeholder message.** Inserting a fake
assistant `Message` into `messages` at turn start would reuse `_assistant_message`, but
it couples UI state to the persisted record, risks a placeholder leaking into history on
error/refresh, and complicates the `on_load` reattach path. A surface keyed on
`streaming` is simpler and has no persistence side effects.

### 2. Immediate, never-blank skeleton

`submit_follow_up` (and the first-load path) optimistically set `streaming = True`
before returning `ChatState.poll_workflow`, so the surface appears on the same render as
the user bubble — no gap while Temporal connects. `progress_timeline()` renders a
skeleton (shimmer rows + phase label) whenever `streaming` is true and
`progress_steps` is still empty, then swaps to real substeps as events arrive.

### 3. Staged step motion via the existing CSS vocabulary (not GSAP)

The progress timeline is a short, discrete list of stages (classify → research →
answer). "Step-based, systematic" motion here is: each new substep enters with the
shared `fyoa-enter` recipe (opacity + blur + rise), the active step carries a subtle
pulse, and completed steps settle. This is expressed with `@keyframes` /
`data-stage` styling in `carbon.css` + `ProgressTimeline.tsx` — zero new dependencies,
consistent with the product-wide motion language, and automatically honoring the
existing `prefers-reduced-motion` collapse. A JS animation library (GSAP) would add
bundle weight and a Reflex-wrapping burden for choreography that CSS step transitions
already deliver on a fixed, small set of steps; it is not warranted.

### 4. Reliable citation anchor

Give the source card container `id=f"source-{src['index']}"` in `components/sources.py`
so the existing `rx.scroll_to(f"source-{index}")` in `handle_cite_click` has a real
target. Because `active_turn()` renders the same `sources_panel(active_sources)`, the
anchors exist during streaming too, so citations refocus on the active turn as well as
completed turns. Highlight already works via `highlighted_source_index`.

## Risks

- **Double action bar / duplicate ids during handoff.** Mitigated: the surface is
  mutually exclusive with the completed turn — it renders only while `streaming` and the
  persisted assistant turn only after `streaming` is false; they never coexist for the
  same turn.
- **Skeleton flash on very fast turns.** Acceptable: a sub-second skeleton still reads as
  "received, working," which is the goal for rapid consecutive interactions.

## Verification

- Manual: submit a query; assert the progress surface + skeleton appear on the same frame
  as the user bubble, substeps and ETA update live, streamed text reveals, and clicking a
  `[n]` marker scrolls its source into view and highlights it — during streaming and after.
- `packages/design-system`: vitest for the ProgressTimeline skeleton state; typecheck.
- `oxlint` + `tsc --noEmit` clean for the design-system diff.
