# Tasks — Restore streaming progress and working citations

## 1. Active-turn streaming surface (root fix)

- [x] 1.1 Add `active_turn()` to `components/thread.py`: gated on `ChatState.streaming`,
      hosting `blocks_list(active_blocks, active_source_indices, streaming=True)`,
      `progress_timeline()`, `sources_panel(active_sources)`, and the live `action_bar`
      (using `active_text` / `active_sources`).
- [x] 1.2 Render `active_turn()` in `pages/chat.py` between `message_thread()` and
      `error_card()`, inside the stick-to-bottom scroll column.
- [x] 1.3 Remove the dead `is_last & ChatState.streaming` branch from `_assistant_message`
      so historical turns render only the completed path.
- [x] 1.4 Verify no duplicate turn on completion handoff (surface unmounts as `messages`
      refreshes and `streaming` flips false). Mutual exclusion holds by construction:
      `active_turn()` renders only while `streaming`; `poll_workflow` refreshes `messages`
      and flips `streaming=False` in the same `async with self` block.

## 2. Immediate, never-blank feedback

- [x] 2.1 In `states/chat.py`, optimistically set `streaming = True` in `submit_follow_up`
      (and the fresh-query load path) before returning `poll_workflow`, so the surface
      appears on the same render as the user bubble. Extracted `_start_active_turn()` to
      also set `progress_state="running"` + clear `active_*`, so the skeleton shows at once.
- [x] 2.2 Skeleton (shimmer rows + phase label) shows when `ChatState.streaming` and
      `progress_steps` is empty; swaps to real substeps on arrival. Implemented inside the
      design-system `ProgressTimeline` (single, unit-tested skeleton) fed by
      `components/progress.py` via `phase_label=ChatState.current_step_label`.

## 3. Staged step motion (design-system)

- [x] 3.1 In `ProgressTimeline.tsx`, mark the most recent step active (`data-active`) and
      render the skeleton state when running with no steps; kept presentational, with pure
      helpers `isSkeleton()` / `activeStepIndex()`.
- [x] 3.2 Added `rxp-progress` base + step-entrance + active-pulse + skeleton keyframes to
      `packages/design-system/src/carbon.css` (transform/opacity/filter only), with the
      `prefers-reduced-motion: reduce` collapse. No `assets/app.css` mirror needed — the app
      consumes the compiled `@reflex-perplexica/design-system/carbon.css` (design_system.py),
      not `app.css`.
- [x] 3.3 vitest: ProgressTimeline skeleton/active logic covered via `isSkeleton` /
      `activeStepIndex`; `oxlint` + `tsc --noEmit` clean; package built (dist refreshed).

## 4. Working citations

- [x] 4.1 In `components/sources.py`, added `id="source-" + src["index"].to_string()` to the
      source card container so `rx.scroll_to(f"source-{index}")` has a target.
- [x] 4.2 `handle_cite_click` fires from both surfaces: `active_turn()` and `_assistant_message`
      render the same `blocks_list(... )` (→ `on_cite=ChatState.handle_cite_click`) and the same
      `sources_panel(...)` anchors, so highlight + scroll work on streaming and completed turns.

## 5. Verification

- [x] 5.0 Build-level binary truth: design-system `tsc --noEmit` + `oxlint` + vitest (78 pass,
      incl. 2 new ProgressTimeline tests) + build; Python chat-state unit tests (6 pass);
      `reflex compile` succeeds (all new components/Vars valid).
- [ ] 5.1 Run the app; submit a query and confirm: progress surface + skeleton appear on
      the same frame as the user bubble; substeps + ETA update live; streamed text reveals
      word-by-word; the surface hands off cleanly to the persisted answer.
- [ ] 5.2 Click a `[n]` marker during streaming and after completion; confirm the source
      scrolls into view and highlights both times.
- [ ] 5.3 Rapid consecutive follow-ups: confirm each turn shows immediate staged feedback
      with no blank gap. Capture a before/after screenshot for the portfolio GIF.
- [ ] 5.4 `prefers-reduced-motion: reduce`: confirm step motion and reveal collapse.

> 5.1–5.4 are live-runtime checks requiring the full local stack (Reflex `reflex run` +
> Temporal worker + LLM keys). The currently-running stack points `:8000`/`:7233` at a
> remote host over SSH tunnels, so it does not exercise these local edits. Pending a
> `make dev` run against the local backend — see the change summary.
