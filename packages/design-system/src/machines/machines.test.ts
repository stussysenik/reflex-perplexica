import { describe, expect, it } from "vitest";
import { createActor } from "xstate";
import { ITERATION_BUDGET, searchModeMachine } from "./searchMode.js";
import { streamingAnswerMachine } from "./streamingAnswer.js";
import { UPLOAD_PENDING_STATES, uploadMachine } from "./upload.js";

const run = <M extends Parameters<typeof createActor>[0]>(machine: M) => {
  const actor = createActor(machine);
  actor.start();
  return actor;
};

describe("searchModeMachine", () => {
  it("starts in balanced", () => {
    expect(run(searchModeMachine).getSnapshot().value).toBe("balanced");
  });

  it("switches from speed to quality (spec scenario)", () => {
    const actor = run(searchModeMachine);
    actor.send({ type: "SELECT", mode: "speed" });
    expect(actor.getSnapshot().value).toBe("speed");
    actor.send({ type: "SELECT", mode: "quality" });
    expect(actor.getSnapshot().value).toBe("quality");
  });

  it("selecting the current mode is a no-op", () => {
    const actor = run(searchModeMachine);
    actor.send({ type: "SELECT", mode: "balanced" });
    expect(actor.getSnapshot().value).toBe("balanced");
  });

  it("exposes the per-mode iteration budget", () => {
    expect(ITERATION_BUDGET).toEqual({ speed: 2, balanced: 6, quality: 25 });
  });
});

describe("streamingAnswerMachine", () => {
  it("visits classifying → researching → answering → done in order", () => {
    const actor = run(streamingAnswerMachine);
    const seen: string[] = [actor.getSnapshot().value as string];
    for (const type of ["START", "CLASSIFIED", "RESEARCHED", "COMPLETED"] as const) {
      actor.send({ type });
      seen.push(actor.getSnapshot().value as string);
    }
    expect(seen).toEqual(["idle", "classifying", "researching", "answering", "done"]);
  });

  it("only one phase is active at a time (value is a single string)", () => {
    const actor = run(streamingAnswerMachine);
    actor.send({ type: "START" });
    expect(typeof actor.getSnapshot().value).toBe("string");
  });

  it("fails from any live phase into error", () => {
    const actor = run(streamingAnswerMachine);
    actor.send({ type: "START" });
    actor.send({ type: "FAIL" });
    expect(actor.getSnapshot().value).toBe("error");
    actor.send({ type: "RESET" });
    expect(actor.getSnapshot().value).toBe("idle");
  });

  it("ignores out-of-phase events (impossible transitions unreachable)", () => {
    const actor = run(streamingAnswerMachine);
    actor.send({ type: "COMPLETED" }); // not valid from idle
    expect(actor.getSnapshot().value).toBe("idle");
  });
});

describe("uploadMachine", () => {
  it("completes the ingestion path idle → ready", () => {
    const actor = run(uploadMachine);
    const seen: string[] = [actor.getSnapshot().value as string];
    for (const type of ["SELECT", "UPLOAD", "PROCESS", "SUCCESS"] as const) {
      actor.send({ type });
      seen.push(actor.getSnapshot().value as string);
    }
    expect(seen).toEqual(["idle", "selecting", "uploading", "processing", "ready"]);
  });

  it("gates research: pending states are exactly the not-yet-ready ones", () => {
    const actor = run(uploadMachine);
    actor.send({ type: "SELECT" });
    actor.send({ type: "UPLOAD" });
    expect(UPLOAD_PENDING_STATES).toContain(actor.getSnapshot().value as string);
    actor.send({ type: "PROCESS" });
    expect(UPLOAD_PENDING_STATES).toContain(actor.getSnapshot().value as string);
    actor.send({ type: "SUCCESS" });
    expect(UPLOAD_PENDING_STATES).not.toContain(actor.getSnapshot().value as string);
  });

  it("fails from processing and retries without re-selecting", () => {
    const actor = run(uploadMachine);
    actor.send({ type: "SELECT" });
    actor.send({ type: "UPLOAD" });
    actor.send({ type: "PROCESS" });
    actor.send({ type: "FAIL" });
    expect(actor.getSnapshot().value).toBe("error");
    actor.send({ type: "RETRY" });
    expect(actor.getSnapshot().value).toBe("uploading");
  });
});
