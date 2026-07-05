# Tasks — finish-product-experience

Read `design.md` first — every decision (D1–D9) referenced below is defined there. Work top-to-bottom; groups are dependency-ordered. Verify each task before checking it off (binary truth: command output or browser observation, not "looks right").

## 1. Workflow identity + stop plumbing (D5, D6) — foundation for everything turn-related

- [x] 1.1 Per-turn workflow IDs: in `states/chat.py`, derive `workflow_id = f"research-{chat_id}-{user_message_id}-a{attempt}"` from the last user message; add `attempt: int` state reset per turn. Unit test: two sequential turns in one chat produce distinct IDs; regeneration increments only the suffix
- [x] 1.2 Prove the follow-up fix: integration test (fake worker, pattern in `tests/integration/test_workflow.py`) — follow-up submit starts a NEW workflow run and streams fresh events; red first against the old fixed-ID behavior if practical
- [x] 1.3 Add `stop` signal to `ResearchWorkflow` in `workflows/research.py`: flag checked between activities; when set, skip remaining stages and exit via the normal completion path with existing blocks and a final progress step labeled "Stopped". Integration test: signal mid-run → workflow completes (not fails) with partial content persisted
- [x] 1.4 `ChatState.stop_generation`: send the signal via the workflow handle, optimistically set `streaming = False`; add `ChatState.regenerate`: guard `not streaming`, call new `chats_repo.remove_last_assistant_message(chat_id)`, increment attempt, re-enter `poll_workflow`. Unit tests for both guards + repo method

## 2. Access gate (D1, D2)

- [x] 2.1 `config.py`: add `gate_password` from env `FYOA_GATE_PASSWORD` (default empty ⇒ gate disabled) + `gate_enabled` property; unit tests for both states
- [x] 2.2 `states/auth.py` `AuthState`: 30-day `rx.Cookie` token; `submit(password)` with `hmac.compare_digest` over sha256 digests; token = HMAC-SHA256(key=password, msg="fyoa-session-v1"); `verified` computed var; `require_gate` on_load guard redirecting to `/login` preserving the requested path; unit tests: correct/wrong password, stale token after rotation fails closed, disabled gate bypasses
- [~] 2.3 Wire `require_gate` into every page's `on_load` (home, chat, discover, library, settings, shared, showcase) and register `/login` (redirects home when already verified). Browser-verify: unauthenticated visit to `/c/x` bounces to `/login` and returns to `/c/x` after login *(code done; browser-verify batched)*
- [~] 2.4 Design the `/login` page per D2: full-viewport, wordmark → field → submit with staggered enter; wrong password shakes the card ~300 ms + `aria-live="polite"` error, focus stays in field; success exits ~180 ms fade/blur then redirect. Browser-verify both paths and reduced-motion (no shake, instant swap) *(code done; browser-verify batched)*
- [x] 2.5 Add `FYOA_GATE_PASSWORD` passthrough to `deploy/docker-compose.yml` and document it in `deploy/README.md`

## 3. Design-system primitives (D3, D4, D7, D8) — React work in `packages/design-system`

- [x] 3.1 Motion vocabulary CSS: `.fyoa-enter` recipe (opacity + blur(4px) + translateY(8px), 450 ms, `cubic-bezier(0.25,0.46,0.45,0.94)`, `--fyoa-enter-delay` stagger), exit + icon-swap patterns, card shadow token, all inside `prefers-reduced-motion: no-preference` with opacity-only fallbacks; `pnpm check` clean
- [x] 3.2 `IconSwap` component: two stacked icons cross-faded by `data-state` (opacity + scale 0.8→1 + blur, 180 ms, CSS transitions so it's interruptible); vitest for state-driven class/attr switching
- [x] 3.3 `ComposerInput` component: auto-grow textarea 1→8 rows then internal scroll, Enter submits / Shift+Enter newline, `disabled`/`busy` states, label/ARIA parity with `text_input`; vitest for key semantics and growth clamp
- [x] 3.4 `StickToBottom` component: stuck-state tracking, ResizeObserver follow while stuck, user upward-scroll unlock, ~24 px re-stick threshold, floating scroll-to-bottom button (enter animation, layered shadow) shown when unstuck; vitest for unlock/re-stick logic *(node pure-logic tests; repo has no jsdom — a listed non-goal)*
- [x] 3.5 `CitedText` `streaming` prop + `useWordReveal` per D3: ~30 ms/word commit cadence, per-word 150 ms fade/blur spans promoted to plain text on animationend/stream end, prefix-mismatch fallback to instant swap, reduced-motion instant commit; vitest: reveal progresses, final DOM has zero spans, citations still tokenize
- [~] 3.6 Bind all four in `reflex_perplexica/design_system.py` (follow existing binding pattern) and add each to `/showcase` with sample props; browser-verify they mount *(bound + showcase wired; browser-verify batched)*

## 4. Wire the streaming experience (D3–D8 integration)

- [~] 4.1 Swap `components/composer.py` input to `ds.composer_input` (keep the 100 ms debounce contract) and replace the send button icon with `IconSwap` send↔stop driven by `ChatState.streaming`; stop click → `ChatState.stop_generation`. Browser-verify: morph animates both directions, Stop acknowledged within one poll cycle *(code done + compiles; browser-verify batched)*
- [~] 4.2 Wrap the `/c/*` thread column in `ds.stick_to_bottom` (thread column becomes the scroll container per D4); pass `ChatState.streaming` for button visibility. Browser-verify: follows stream, unlocks on scroll-up, button returns and re-sticks *(code done + compiles; browser-verify batched)*
- [~] 4.3 Pass `streaming=True` into the active turn's `cited_text` in `components/blocks.py`/`thread.py`; persisted turns unchanged. Browser-verify: words materialize continuously despite 250 ms polls; after completion, inspect DOM for zero animation spans *(code done + compiles; browser-verify batched)*
- [~] 4.4 Add Regenerate to `components/action_bar.py` (last assistant turn only, disabled while streaming) wired to `ChatState.regenerate`; browser-verify: old answer replaced by a fresh streaming run *(code done + compiles; browser-verify batched)*
- [~] 4.5 Apply the enter recipe: answer container on mount, source cards + suggestion chips staggered 60–100 ms; Copy↔Check via `IconSwap` in the action bar; `tabular-nums` on ETA/elapsed labels; `text-wrap: pretty` on answer prose, `balance` on headings; card shadow token on source cards + composer. Browser-verify at 375 px and 1280 px, both themes, plus reduced-motion pass *(code done + compiles; browser-verify batched)*

## 5. Absorbed hardening (D9) — finish `add-command-workspace-and-hardening` items

- [ ] 5.1 Command palette browser verification (old task 2.3): ⌘K open → filter → execute → close, focus restored to the invoking element
- [ ] 5.2 PWA icons (old 3.1): generate 192/512/512-maskable PNGs + apple-touch-icon via `scripts/gen_icons.py`; reference in `manifest.webmanifest` and head links
- [ ] 5.3 Service worker v2 (old 3.2): versioned caches, precached shell, stale-while-revalidate statics, network-first navigations + offline fallback, skipWaiting/clientsClaim
- [ ] 5.4 Shell viewport polish (old 3.3): `viewport-fit=cover` + safe-area insets; devtools installability audit passes and offline shell loads
- [ ] 5.5 CI (old 9.1): `.github/workflows/ci.yml` gating `pnpm check` + ruff + mypy + pytest (unit + integration); `release.yml` running semantic-release off `.releaserc.json`
- [ ] 5.6 Conventional commits (old 9.2): land this change as conventional commits; `npx semantic-release --dry-run` computes the expected next version

## 6. Close out

- [ ] 6.1 Amend `openspec/changes/add-command-workspace-and-hardening/tasks.md`: mark 2.3/3.x/9.x done-here (pointer to this change), mark 8.1 Playwright **deferred** with one-line rationale; archive that change
- [x] 6.2 Full gate to zero: `pnpm check` (oxlint, tsc, vitest) + `ruff check` + `mypy` + `pytest tests/unit tests/integration` — all green, no skips added *(verified 2026-07-05: pytest 78 passed, pnpm check tsc+oxlint+76 vitest, ruff clean, mypy clean on 66 files)*
- [ ] 6.3 `openspec validate finish-product-experience --strict --no-interactive` passes; sync delta specs and archive this change
