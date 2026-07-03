import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "../lib/cn.js";

/** Follow-up suggestions rendered as chips; activating one submits it as a query. */
export const suggestionChipsVariants = cva("rxp-suggestions", {
  variants: {
    size: { sm: "rxp-suggestions--sm", md: "rxp-suggestions--md" },
  },
  defaultVariants: { size: "md" },
});

export interface SuggestionChipsProps extends VariantProps<typeof suggestionChipsVariants> {
  questions: string[];
  onSelect?: (question: string) => void;
  className?: string;
}

export function SuggestionChips({
  questions,
  onSelect,
  size = "md",
  className,
}: SuggestionChipsProps) {
  if (questions.length === 0) return null;
  return (
    <ul className={cn(suggestionChipsVariants({ size }), className)} aria-label="Follow-up suggestions">
      {questions.map((q) => (
        <li key={q}>
          <button type="button" className="rxp-suggestion-chip" onClick={() => onSelect?.(q)}>
            {q}
          </button>
        </li>
      ))}
    </ul>
  );
}
