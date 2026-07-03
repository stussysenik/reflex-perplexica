import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "../lib/cn.js";

/**
 * Renders answer text with interactive inline `[n]` citation markers. Each marker
 * is a real button that reports its index so the host (Reflex) can open the
 * sources panel and scroll/highlight the matching source. Markers whose index is
 * not in `validIndices` render inert (dangling citations are never clickable).
 */
export const citedTextVariants = cva("rxp-cited", {
  variants: {
    size: { sm: "rxp-cited--sm", md: "rxp-cited--md" },
  },
  defaultVariants: { size: "md" },
});

const CITATION_RE = /\[(\d+)\]/g;

export type CitedSegment =
  | { type: "text"; value: string }
  | { type: "cite"; index: number };

/** Split answer text into plain-text and citation-marker segments. */
export function parseCitations(text: string): CitedSegment[] {
  const segments: CitedSegment[] = [];
  let last = 0;
  for (const match of text.matchAll(CITATION_RE)) {
    const start = match.index ?? 0;
    if (start > last) segments.push({ type: "text", value: text.slice(last, start) });
    segments.push({ type: "cite", index: Number(match[1]) });
    last = start + match[0].length;
  }
  if (last < text.length) segments.push({ type: "text", value: text.slice(last) });
  return segments;
}

export interface CitedTextProps extends VariantProps<typeof citedTextVariants> {
  text: string;
  onCite?: (index: number) => void;
  validIndices?: number[];
  className?: string;
}

export function CitedText({ text, onCite, validIndices, size = "md", className }: CitedTextProps) {
  const valid = validIndices ? new Set(validIndices) : null;
  // Keys are computed from each segment's character offset — stable and unique
  // for a given (immutable) answer text, so no array-index keys are needed.
  const keyed: Array<{ seg: CitedSegment; key: string }> = [];
  let offset = 0;
  for (const seg of parseCitations(text)) {
    keyed.push({ seg, key: seg.type === "text" ? `t${offset}` : `c${offset}` });
    offset += seg.type === "text" ? seg.value.length : `[${seg.index}]`.length;
  }
  return (
    <span className={cn(citedTextVariants({ size }), className)}>
      {keyed.map(({ seg, key }) =>
        seg.type === "text" ? (
          <span key={key}>{seg.value}</span>
        ) : valid && !valid.has(seg.index) ? (
          <span key={key} className="rxp-cite-marker rxp-cite-marker--inert">
            [{seg.index}]
          </span>
        ) : (
          <button
            key={key}
            type="button"
            className="rxp-cite-marker"
            aria-label={`Citation ${seg.index}`}
            onClick={() => onCite?.(seg.index)}
          >
            [{seg.index}]
          </button>
        ),
      )}
    </span>
  );
}
