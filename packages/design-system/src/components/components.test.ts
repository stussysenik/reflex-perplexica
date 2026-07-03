import { describe, expect, it } from "vitest";
import { parseCitations } from "./CitedText.js";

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
