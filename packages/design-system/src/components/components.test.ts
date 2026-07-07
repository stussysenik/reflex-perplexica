import { describe, expect, it } from "vitest";
import { parseCitations } from "./CitedText.js";
import { cycleIndex, filterCommands } from "./CommandPalette.js";
import type { CommandItem } from "./CommandPalette.js";
import { iconSwapState } from "./IconSwap.js";
import { activeStepIndex, isSkeleton } from "./ProgressTimeline.js";
import { clampHeight, composerKeyIntent } from "./ComposerInput.js";
import { isNearBottom, nextStuck } from "./StickToBottom.js";
import {
  animatingWords,
  flush,
  ingest,
  initReveal,
  settle,
  settledText,
  splitWords,
  tick,
} from "./wordReveal.js";

describe("parseCitations", () => {
  it("splits text and citation markers in order", () => {
    const segments = parseCitations("A claim [2] and another [1].");
    expect(segments).toEqual([
      { type: "text", value: "A claim " },
      { type: "cite", index: 2 },
      { type: "text", value: " and another " },
      { type: "cite", index: 1 },
      { type: "text", value: "." },
    ]);
  });

  it("returns a single text segment when there are no citations", () => {
    expect(parseCitations("plain answer")).toEqual([{ type: "text", value: "plain answer" }]);
  });

  it("handles adjacent markers", () => {
    const segments = parseCitations("see [1][2]");
    expect(segments.filter((s) => s.type === "cite")).toHaveLength(2);
  });
});

describe("filterCommands", () => {
  const commands: CommandItem[] = [
    { id: "new-chat", label: "New chat", group: "Actions" },
    { id: "go-library", label: "Go to Library", hint: "⌘L", group: "Navigate" },
    { id: "chat-1", label: "Why is the sky blue?", group: "Recent" },
  ];

  it("returns everything for an empty query", () => {
    expect(filterCommands(commands, "")).toEqual(commands);
    expect(filterCommands(commands, "   ")).toEqual(commands);
  });

  it("matches case-insensitively on label", () => {
    expect(filterCommands(commands, "LIB").map((c) => c.id)).toEqual(["go-library"]);
  });

  it("matches on hint text", () => {
    expect(filterCommands(commands, "⌘l").map((c) => c.id)).toEqual(["go-library"]);
  });

  it("preserves input order across groups", () => {
    expect(filterCommands(commands, "y").map((c) => c.id)).toEqual([
      "go-library",
      "chat-1",
    ]);
  });

  it("returns empty for no matches", () => {
    expect(filterCommands(commands, "zzz")).toEqual([]);
  });
});

describe("cycleIndex", () => {
  it("steps forward and wraps at the end", () => {
    expect(cycleIndex(0, 1, 3)).toBe(1);
    expect(cycleIndex(2, 1, 3)).toBe(0);
  });

  it("steps backward and wraps at the start", () => {
    expect(cycleIndex(0, -1, 3)).toBe(2);
  });

  it("returns -1 for an empty list", () => {
    expect(cycleIndex(0, 1, 0)).toBe(-1);
  });
});

describe("iconSwapState", () => {
  it("maps active flag to the shown slot", () => {
    expect(iconSwapState(false)).toBe("primary");
    expect(iconSwapState(true)).toBe("secondary");
  });
});

describe("ProgressTimeline logic", () => {
  it("shows the skeleton only while running with no steps", () => {
    expect(isSkeleton("running", 0)).toBe(true);
    expect(isSkeleton("running", 2)).toBe(false);
    expect(isSkeleton("done", 0)).toBe(false);
    expect(isSkeleton("error", 0)).toBe(false);
    expect(isSkeleton(undefined, 0)).toBe(false);
  });

  it("marks the most recent step active, or -1 when empty", () => {
    expect(activeStepIndex(0)).toBe(-1);
    expect(activeStepIndex(1)).toBe(0);
    expect(activeStepIndex(3)).toBe(2);
  });
});

describe("composerKeyIntent", () => {
  it("submits on plain Enter", () => {
    expect(composerKeyIntent({ key: "Enter", shiftKey: false })).toBe("submit");
  });

  it("inserts a newline on Shift+Enter", () => {
    expect(composerKeyIntent({ key: "Enter", shiftKey: true })).toBe("newline");
  });

  it("does nothing during IME composition or other keys", () => {
    expect(composerKeyIntent({ key: "Enter", shiftKey: false, isComposing: true })).toBe("none");
    expect(composerKeyIntent({ key: "a", shiftKey: false })).toBe("none");
  });
});

describe("clampHeight", () => {
  const ROW = 24;
  it("grows with content between the row bounds", () => {
    expect(clampHeight(72, ROW, 1, 8)).toEqual({ heightPx: 72, scroll: false });
  });

  it("caps at maxRows and flags internal scroll", () => {
    expect(clampHeight(1000, ROW, 1, 8)).toEqual({ heightPx: 8 * ROW, scroll: true });
  });

  it("never shrinks below minRows", () => {
    expect(clampHeight(4, ROW, 1, 8)).toEqual({ heightPx: ROW, scroll: false });
  });
});

describe("stick-to-bottom logic", () => {
  it("treats within-threshold as at-bottom", () => {
    expect(isNearBottom(0)).toBe(true);
    expect(isNearBottom(24)).toBe(true);
    expect(isNearBottom(25)).toBe(false);
  });

  it("unlocks on an upward scroll away from the bottom", () => {
    expect(nextStuck(true, { userScrolledUp: true, distanceFromBottom: 400 })).toBe(false);
  });

  it("re-sticks once back near the bottom", () => {
    expect(nextStuck(false, { userScrolledUp: false, distanceFromBottom: 10 })).toBe(true);
  });

  it("keeps following on content growth while stuck", () => {
    expect(nextStuck(true, { userScrolledUp: false, distanceFromBottom: 5 })).toBe(true);
  });
});

describe("word reveal", () => {
  it("splits losslessly so tokens rejoin to the source", () => {
    const text = "solid-state batteries [1] are safer.";
    expect(splitWords(text).join("")).toBe(text);
  });

  it("progresses one word per tick and never past the target", () => {
    let s = ingest(initReveal(), "one two three four");
    expect(s.revealed).toBe(0);
    s = tick(tick(s));
    expect(s.revealed).toBe(2);
    s = tick(tick(tick(s)));
    expect(s.revealed).toBe(4); // clamped at the word count
  });

  it("hard-swaps on a non-prefix update (append-only guard)", () => {
    const s = ingest(ingest(initReveal(), "hello world"), "goodbye");
    expect(s.settled).toBe(s.words.length); // instant, fully settled
    expect(settledText(s)).toBe("goodbye");
  });

  it("leaves zero animating words after flush (clean DOM teardown)", () => {
    let s = ingest(initReveal(), "a full sentence here");
    s = tick(tick(s));
    expect(animatingWords(s).length).toBeGreaterThan(0);
    s = flush(s);
    expect(animatingWords(s)).toEqual([]);
    expect(settledText(s)).toBe("a full sentence here");
  });

  it("keeps citations tokenizable after words settle", () => {
    const s = flush(settle(ingest(initReveal(), "A claim [1] holds."), 2));
    const cites = parseCitations(settledText(s)).filter((seg) => seg.type === "cite");
    expect(cites.some((c) => c.type === "cite" && c.index === 1)).toBe(true);
  });
});
