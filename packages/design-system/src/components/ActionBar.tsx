import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "../lib/cn.js";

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
  return (
    <div className={cn(actionBarVariants({ layout }), className)} role="toolbar" aria-label="Answer actions">
      <button type="button" className="rxp-action" onClick={() => onCopy?.("formatted")} aria-label="Copy answer">
        Copy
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
