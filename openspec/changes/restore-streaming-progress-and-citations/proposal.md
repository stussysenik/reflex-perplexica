# Restore streaming progress and working citations

## Why

During a research turn the answer area is **blank** — no streamed text, no progress
timeline, no ETA — until the workflow fully completes, at which point the finished
answer pops in at once. This is not a model-latency problem; the streaming data
pipeline works (`ChatState.poll_workflow` fills `active_blocks`, `active_sources`,
`progress_steps`, `progress_eta` every 250 ms). The problem is that **the streaming
UI has no surface to render into**:

- The active-turn UI (word-by-word reveal, `progress_timeline()`, live action bar) is
  defined only inside `_assistant_message`, gated on `is_last & ChatState.streaming`
  (`components/thread.py:32-49`).
- But during a turn the last item in `ChatState.messages` is the **user** message —
  no assistant message is inserted until the workflow completes and `messages` is
  refreshed from the DB (`states/chat.py:298-303`). So `render_message` dispatches the
  last row to `_user_message` and the streaming branch — and the `progress_timeline`
  nested inside it — is never mounted.

The result: the already-built "Continuous streamed text reveal" and "Research progress
and failure attribution" behaviors are dark for the entire turn. The user cannot tell
what stage the system is in, whether it is working, or how long is left.

Separately, **inline citations do not refocus**: `handle_cite_click` scrolls to
`source-{index}` (`states/chat.py:367`) but the source card renders **no matching DOM
id** (`components/sources.py:25`), so activation highlights nothing reachable and the
scroll silently no-ops.

## What Changes

- **Add an active-turn streaming surface** — a dedicated render host, driven by
  `ChatState.streaming` rather than by a persisted assistant message, that shows the
  streamed reveal, the progress timeline, the sources panel, and the live action bar
  for the in-flight turn. This is the root fix: it gives every already-built streaming
  behavior a place to appear.
- **Immediate, never-blank feedback** — the moment a turn starts, the surface shows a
  "Research Progress" host with a **skeleton** and the current phase, before the first
  substep or token arrives, and stays visible for the whole streaming window.
- **Staged, step-based motion** — phase/substep transitions animate as discrete steps
  (enter + active-pulse) using the existing `fyoa-*` / `rxp-progress` CSS motion
  vocabulary (no new animation dependency), so the process reads as a system moving
  through classify → research → answer.
- **Working citations** — give each source card a stable `source-{index}` anchor so
  activating a `[n]` marker reliably scrolls it into view and highlights it, on both
  the active (streaming) turn and completed turns.
- **Retire the dead branch** — remove the never-reached `is_last & streaming` branch in
  `_assistant_message`; historical turns render the simple completed path only.

Non-goals: no change to the Temporal workflow, the reveal cadence
(`finish-product-experience`), scroll-follow behavior, or the answer synthesis pipeline.

## Impact

- Affected specs: `product-surface` (Active-turn streaming surface [ADDED]; Research
  progress and failure attribution [MODIFIED]; Citation interaction [MODIFIED]),
  `design-system` (Progress timeline skeleton and step motion [ADDED]).
- Affected code: `components/thread.py`, `components/progress.py`, `components/sources.py`,
  `pages/chat.py`, `states/chat.py` (optimistic `streaming` on submit),
  `packages/design-system` ProgressTimeline + `carbon.css`.
- User-visible: instant "it's working" feedback, live staged progress with ETA, live
  streamed text, and citations that jump to their source. Fixes two accepted
  requirements the current build regresses against.
