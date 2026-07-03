import { setup } from "xstate";

/**
 * Upload flow for attaching files to a research query, mirroring the ingestion
 * pipeline: `idle → selecting → uploading → processing → ready`, with `error`
 * reachable from either work state. `processing` is the parse→chunk→embed step;
 * research is gated by the host until every file reaches `ready`. `ready` and
 * `error` allow `RESET` back to idle; `error` also allows `RETRY`.
 */
export type UploadEvent =
  | { type: "SELECT" }
  | { type: "UPLOAD" }
  | { type: "PROCESS" }
  | { type: "SUCCESS" }
  | { type: "FAIL" }
  | { type: "RETRY" }
  | { type: "RESET" };

export const uploadMachine = setup({
  types: { events: {} as UploadEvent },
}).createMachine({
  id: "upload",
  initial: "idle",
  states: {
    idle: { on: { SELECT: { target: "selecting" } } },
    selecting: { on: { UPLOAD: { target: "uploading" }, RESET: { target: "idle" } } },
    uploading: { on: { PROCESS: { target: "processing" }, FAIL: { target: "error" } } },
    processing: { on: { SUCCESS: { target: "ready" }, FAIL: { target: "error" } } },
    ready: { on: { RESET: { target: "idle" } } },
    error: { on: { RETRY: { target: "uploading" }, RESET: { target: "idle" } } },
  },
});

/** States in which the file is not yet usable — the host gates research on these. */
export const UPLOAD_PENDING_STATES = ["selecting", "uploading", "processing"] as const;
