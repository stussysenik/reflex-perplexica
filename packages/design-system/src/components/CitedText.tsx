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

// Matches single and grouped citation markers: [3] and [3, 4]. Grouped markers
// (the synthesizer emits these freely) split into one interactive pill per index.
const CITATION_RE = /\[(\d+(?:\s*,\s*\d+)*)\]/g;
// Inline emphasis the synthesizer actually emits: **bold** and `code`. Single-*
// italic is deliberately unsupported — it collides with `* ` bullet markers.
const INLINE_RE = /(\*\*[^*]+\*\*|`[^`]+`)/g;

// ~30 ms/word commit cadence — one 250 ms poll lump reads as a continuous reveal.
const COMMIT_INTERVAL_MS = 30;

export type CitedSegment =
  | { type: "text"; value: string }
  | { type: "cite"; index: number };

/** Split answer text into plain-text and citation-marker segments (grouped → many). */
export function parseCitations(text: string): CitedSegment[] {
  const segments: CitedSegment[] = [];
  let last = 0;
  for (const match of text.matchAll(CITATION_RE)) {
    const start = match.index ?? 0;
    if (start > last) segments.push({ type: "text", value: text.slice(last, start) });
    for (const part of (match[1] ?? "").split(",")) {
      const index = Number(part.trim());
      if (!Number.isNaN(index)) segments.push({ type: "cite", index });
    }
    last = start + match[0].length;
  }
  if (last < text.length) segments.push({ type: "text", value: text.slice(last) });
  return segments;
}

function citeNode(
  index: number,
  valid: Set<number> | null,
  onCite: ((index: number) => void) | undefined,
  key: string,
): React.ReactNode {
  if (valid && !valid.has(index)) {
    return (
      <span key={key} className="rxp-cite-marker rxp-cite-marker--inert">
        [{index}]
      </span>
    );
  }
  return (
    <button
      key={key}
      type="button"
      className="rxp-cite-marker"
      aria-label={`Citation ${index}`}
      onClick={() => onCite?.(index)}
    >
      [{index}]
    </button>
  );
}

/** Format a citation-free text run: **bold** and `code`, else plain. */
function formatInline(text: string, keyBase: string): React.ReactNode[] {
  const nodes: React.ReactNode[] = [];
  let last = 0;
  let i = 0;
  for (const m of text.matchAll(INLINE_RE)) {
    const start = m.index ?? 0;
    if (start > last) nodes.push(<span key={`${keyBase}-t${i++}`}>{text.slice(last, start)}</span>);
    const tok = m[0];
    if (tok.startsWith("**")) {
      nodes.push(<strong key={`${keyBase}-b${i++}`}>{tok.slice(2, -2)}</strong>);
    } else {
      nodes.push(
        <code key={`${keyBase}-c${i++}`} className="rxp-cited__code">
          {tok.slice(1, -1)}
        </code>,
      );
    }
    last = start + tok.length;
  }
  if (last < text.length) nodes.push(<span key={`${keyBase}-t${i++}`}>{text.slice(last)}</span>);
  return nodes;
}

/** Render a line of inline content: emphasis + interactive citation pills. */
function renderInline(
  text: string,
  valid: Set<number> | null,
  onCite: ((index: number) => void) | undefined,
  keyBase: string,
): React.ReactNode[] {
  const nodes: React.ReactNode[] = [];
  let i = 0;
  for (const seg of parseCitations(text)) {
    if (seg.type === "text") nodes.push(...formatInline(seg.value, `${keyBase}-${i++}`));
    else nodes.push(citeNode(seg.index, valid, onCite, `${keyBase}-c${i++}`));
  }
  return nodes;
}

/** Streaming path: flat inline render (no block markdown mid-reveal). */
function renderSegments(
  text: string,
  valid: Set<number> | null,
  onCite?: (index: number) => void,
): React.ReactNode[] {
  return renderInline(text, valid, onCite, "s");
}

const HEADING_RE = /^(#{1,3})\s+(.*)$/;
const LIST_ITEM_RE = /^(?:[*-]|\d+\.)\s+(.*)$/;

/** Render the settled answer as markdown blocks (paragraphs, lists, headings). */
function renderMarkdown(
  text: string,
  valid: Set<number> | null,
  onCite?: (index: number) => void,
): React.ReactNode[] {
  const out: React.ReactNode[] = [];
  let para: string[] = [];
  let list: string[] | null = null;
  let bi = 0;

  const flushPara = () => {
    if (para.length) {
      const k = `p${bi++}`;
      out.push(
        <p key={k} className="rxp-cited__p">
          {renderInline(para.join(" "), valid, onCite, k)}
        </p>,
      );
      para = [];
    }
  };
  const flushList = () => {
    if (list) {
      const items = list;
      const k = `u${bi++}`;
      out.push(
        <ul key={k} className="rxp-cited__ul">
          {items.map((li, j) => (
            <li key={`${k}:${li}`} className="rxp-cited__li">
              {renderInline(li, valid, onCite, `${k}-${j}`)}
            </li>
          ))}
        </ul>,
      );
      list = null;
    }
  };

  for (const line of text.split("\n")) {
    const t = line.trim();
    if (!t) {
      flushPara();
      flushList();
      continue;
    }
    const heading = HEADING_RE.exec(t);
    const item = LIST_ITEM_RE.exec(t);
    if (heading) {
      flushPara();
      flushList();
      const k = `h${bi++}`;
      const level = (heading[1] ?? "#").length;
      out.push(
        <div key={k} className={`rxp-cited__h rxp-cited__h${level}`}>
          {renderInline(heading[2] ?? "", valid, onCite, k)}
        </div>,
      );
    } else if (item) {
      flushPara();
      if (!list) list = [];
      list.push(item[1] ?? "");
    } else {
      flushList();
      para.push(t);
    }
  }
  flushPara();
  flushList();
  return out;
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

  // Not streaming ⇒ the final markdown render (blocks, emphasis, citation pills;
  // no animation wrappers).
  if (!streaming) {
    return (
      <div className={cn(citedTextVariants({ size }), className)}>
        {renderMarkdown(text, valid, onCite)}
      </div>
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
