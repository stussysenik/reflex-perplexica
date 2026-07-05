import { useEffect, useRef, useState } from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "../lib/cn.js";
import { IconSwap } from "./IconSwap.js";

const CopyGlyph = () => (
  <svg width="15" height="15" viewBox="0 0 24 24" fill="none" aria-hidden="true">
    <rect x="9" y="9" width="11" height="11" rx="2" stroke="currentColor" strokeWidth="2" />
    <path
      d="M5 15V5a2 2 0 012-2h8"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
    />
  </svg>
);

const CheckGlyph = () => (
  <svg width="15" height="15" viewBox="0 0 24 24" fill="none" aria-hidden="true">
    <path
      d="M5 13l4 4L19 7"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
    />
  </svg>
);

/**
 * Per-answer action bar. Presentational: every control dispatches an intent the
 * host (Reflex) fulfils — copy variants, share, bookmark, export MD/PDF, and
 * text-to-speech with play/pause. `bookmarked` and `ttsState` reflect host state.
 */
export const actionBarVariants = cva("rxp-actionbar", {
  variants: {
    layout: { row: "rxp-actionbar--row", wrap: "rxp-actionbar--wrap" },
  },
  defaultVariants: { layout: "row" },
});

export type CopyKind = "formatted" | "plain" | "with-sources";
export type TtsState = "idle" | "playing" | "paused";

export interface ActionBarProps extends VariantProps<typeof actionBarVariants> {
  bookmarked?: boolean;
  ttsState?: TtsState;
  onCopy?: (kind: CopyKind) => void;
  onShare?: () => void;
  onBookmark?: () => void;
  onExportMarkdown?: () => void;
  onExportPdf?: () => void;
  onTts?: () => void;
  className?: string;
}

export function ActionBar({
  bookmarked = false,
  ttsState = "idle",
  onCopy,
  onShare,
  onBookmark,
  onExportMarkdown,
  onExportPdf,
  onTts,
  layout = "row",
  className,
}: ActionBarProps) {
  const [copied, setCopied] = useState(false);
  const resetTimer = useRef<ReturnType<typeof setTimeout>>(undefined);
  useEffect(() => () => clearTimeout(resetTimer.current), []);

  const handleCopy = () => {
    onCopy?.("formatted");
    setCopied(true);
    clearTimeout(resetTimer.current);
    resetTimer.current = setTimeout(() => setCopied(false), 1600);
  };

  return (
    <div className={cn(actionBarVariants({ layout }), className)} role="toolbar" aria-label="Answer actions">
      <button
        type="button"
        className="rxp-action rxp-action--icon"
        onClick={handleCopy}
        aria-label={copied ? "Copied" : "Copy answer"}
      >
        <IconSwap active={copied}>
          <CopyGlyph />
          <CheckGlyph />
        </IconSwap>
      </button>
      <button type="button" className="rxp-action" onClick={() => onCopy?.("plain")} aria-label="Copy as plain text">
        Copy plain
      </button>
      <button
        type="button"
        className="rxp-action"
        onClick={() => onCopy?.("with-sources")}
        aria-label="Copy with sources"
      >
        Copy + sources
      </button>
      <button type="button" className="rxp-action" onClick={() => onShare?.()} aria-label="Share answer">
        Share
      </button>
      <button
        type="button"
        className="rxp-action"
        data-active={bookmarked ? "true" : "false"}
        aria-pressed={bookmarked}
        onClick={() => onBookmark?.()}
        aria-label={bookmarked ? "Remove bookmark" : "Bookmark answer"}
      >
        {bookmarked ? "Bookmarked" : "Bookmark"}
      </button>
      <button type="button" className="rxp-action" onClick={() => onExportMarkdown?.()} aria-label="Export as Markdown">
        Markdown
      </button>
      <button type="button" className="rxp-action" onClick={() => onExportPdf?.()} aria-label="Export as PDF">
        PDF
      </button>
      <button
        type="button"
        className="rxp-action"
        data-tts={ttsState}
        onClick={() => onTts?.()}
        aria-label={ttsState === "playing" ? "Pause narration" : "Play narration"}
      >
        {ttsState === "playing" ? "Pause" : "Listen"}
      </button>
    </div>
  );
}
