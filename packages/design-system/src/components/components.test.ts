import { describe, expect, it } from "vitest";
import { parseCitations } from "./CitedText.js";
import { cycleIndex, filterCommands } from "./CommandPalette.js";
import type { CommandItem } from "./CommandPalette.js";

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
