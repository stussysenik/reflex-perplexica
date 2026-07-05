import { useCallback, useEffect, useState } from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "../lib/cn.js";
import {
  animatingWords,
  flush,
  ingest,
  initReveal,
  type RevealState,
  settle,
  settledText,
  tick,
} from "./wordReveal.js";

/**
 * Renders answer text with interactive inline `[n]` citation markers. Each marker
 * is a real button that reports its index so the host (Reflex) can open the
 * sources panel and scroll/highlight the matching source. Markers whose index is
 * not in `validIndices` render inert (dangling citations are never clickable).
 *
 * With `streaming`, text reveals word-by-word (D3): the settled prefix renders
 * through the normal citation pipeline while freshly-committed words fade/blur in
 * as transient spans. When `streaming` flips false the whole answer renders as
 * plain citation-aware text — zero animation wrappers remain in the DOM.
 */
export const citedTextVariants = cva("rxp-cited", {
  variants: {
    size: { sm: "rxp-cited--sm", md: "rxp-cited--md" },
  },
  defaultVariants: { size: "md" },
});

const CITATION_RE = /\[(\d+)\]/g;

// ~30 ms/word commit cadence — one 250 ms poll lump reads as a continuous reveal.
const COMMIT_INTERVAL_MS = 30;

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

function renderSegments(
  text: string,
  valid: Set<number> | null,
  onCite?: (index: number) => void,
): React.ReactNode[] {
  const nodes: React.ReactNode[] = [];
  let offset = 0;
  for (const seg of parseCitations(text)) {
    const key = seg.type === "text" ? `t${offset}` : `c${offset}`;
    if (seg.type === "text") {
      nodes.push(<span key={key}>{seg.value}</span>);
    } else if (valid && !valid.has(seg.index)) {
      nodes.push(
        <span key={key} className="rxp-cite-marker rxp-cite-marker--inert">
          [{seg.index}]
        </span>,
      );
    } else {
      nodes.push(
        <button
          key={key}
          type="button"
          className="rxp-cite-marker"
          aria-label={`Citation ${seg.index}`}
          onClick={() => onCite?.(seg.index)}
        >
          [{seg.index}]
        </button>,
      );
    }
    offset += seg.type === "text" ? seg.value.length : `[${seg.index}]`.length;
  }
  return nodes;
}

function usePrefersReducedMotion(): boolean {
  const [reduced, setReduced] = useState(false);
  useEffect(() => {
    if (typeof window === "undefined" || !window.matchMedia) return;
    const mq = window.matchMedia("(prefers-reduced-motion: reduce)");
    const sync = () => setReduced(mq.matches);
    sync();
    mq.addEventListener("change", sync);
    return () => mq.removeEventListener("change", sync);
  }, []);
  return reduced;
}

function useWordReveal(
  text: string,
  streaming: boolean,
): { state: RevealState; onSettle: (index: number) => void } {
  const reduced = usePrefersReducedMotion();
  const [state, setState] = useState<RevealState>(initReveal);

  useEffect(() => {
    setState((s) => ingest(s, text, { instant: !streaming || reduced }));
  }, [text, streaming, reduced]);

  useEffect(() => {
    if (!streaming || reduced) {
      setState((s) => flush(s));
      return;
    }
    const id = setInterval(() => setState((s) => tick(s)), COMMIT_INTERVAL_MS);
    return () => clearInterval(id);
  }, [streaming, reduced]);

  const onSettle = useCallback((index: number) => setState((s) => settle(s, index)), []);
  return { state, onSettle };
}

export interface CitedTextProps extends VariantProps<typeof citedTextVariants> {
  text: string;
  onCite?: (index: number) => void;
  validIndices?: number[];
  /** When true, reveal text word-by-word; tears down to plain text on completion. */
  streaming?: boolean;
  className?: string;
}

export function CitedText({
  text,
  onCite,
  validIndices,
  size = "md",
  streaming = false,
  className,
}: CitedTextProps) {
  const valid = validIndices ? new Set(validIndices) : null;
  const { state, onSettle } = useWordReveal(text, streaming);

  // Not streaming ⇒ the plain, citation-aware render (no animation wrappers).
  if (!streaming) {
    return (
      <span className={cn(citedTextVariants({ size }), className)}>
        {renderSegments(text, valid, onCite)}
      </span>
    );
  }

  const settled = settledText(state);
  const animating = animatingWords(state);
  const base = state.settled;
  return (
    <span className={cn(citedTextVariants({ size }), className)}>
      {renderSegments(settled, valid, onCite)}
      {animating.map((word, i) => (
        <span
          key={`reveal-${base + i}`}
          className="rxp-reveal-word"
          onAnimationEnd={() => onSettle(base + i)}
        >
          {word}
        </span>
      ))}
    </span>
  );
}
