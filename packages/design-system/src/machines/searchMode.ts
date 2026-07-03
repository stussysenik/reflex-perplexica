import { setup } from "xstate";

/**
 * Search-mode selector. Each mode carries the hard iteration cap the research
 * loop is allowed (speed=2, balanced=6, quality=25 — matching the reference's
 * `search_mode_configs`). The three modes are named machine states, so exactly
 * one is ever active — the UI can never present a mixed mode.
 */
export type SearchMode = "speed" | "balanced" | "quality";

export const ITERATION_BUDGET: Record<SearchMode, number> = {
  speed: 2,
  balanced: 6,
  quality: 25,
};

export type SearchModeEvent = { type: "SELECT"; mode: SearchMode };

/** SELECT transitions to the named state matching `event.mode` (self-select is a no-op). */
const selectTo = (mode: SearchMode) => ({
  target: mode,
  guard: ({ event }: { event: SearchModeEvent }) => event.mode === mode,
});

export const searchModeMachine = setup({
  types: { events: {} as SearchModeEvent },
}).createMachine({
  id: "searchMode",
  initial: "balanced",
  states: {
    speed: { on: { SELECT: [selectTo("balanced"), selectTo("quality")] } },
    balanced: { on: { SELECT: [selectTo("speed"), selectTo("quality")] } },
    quality: { on: { SELECT: [selectTo("speed"), selectTo("balanced")] } },
  },
});
