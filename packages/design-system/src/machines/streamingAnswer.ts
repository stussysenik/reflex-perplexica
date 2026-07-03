import { setup } from "xstate";

/**
 * Streaming-answer phases. A single active state per snapshot guarantees the
 * view never renders two phases at once; the happy path visits
 * `classifying → researching → answering → done` in order. `FAIL` from any
 * live phase moves to `error`; `RESET` returns to `idle` for a new query.
 */
export type StreamingAnswerEvent =
  | { type: "START" }
  | { type: "CLASSIFIED" }
  | { type: "RESEARCHED" }
  | { type: "COMPLETED" }
  | { type: "FAIL" }
  | { type: "RESET" };

const FAIL_TO_ERROR = { FAIL: { target: "error" } } as const;

export const streamingAnswerMachine = setup({
  types: { events: {} as StreamingAnswerEvent },
}).createMachine({
  id: "streamingAnswer",
  initial: "idle",
  states: {
    idle: { on: { START: { target: "classifying" } } },
    classifying: { on: { CLASSIFIED: { target: "researching" }, ...FAIL_TO_ERROR } },
    researching: { on: { RESEARCHED: { target: "answering" }, ...FAIL_TO_ERROR } },
    answering: { on: { COMPLETED: { target: "done" }, ...FAIL_TO_ERROR } },
    done: { on: { RESET: { target: "idle" } } },
    error: { on: { RESET: { target: "idle" } } },
  },
});
