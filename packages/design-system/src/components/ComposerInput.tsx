import { forwardRef, useCallback, useLayoutEffect, useRef } from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "../lib/cn.js";

/**
 * Multiline auto-growing composer (D8). Grows from one row up to `maxRows`, then
 * scrolls internally. Enter submits; Shift+Enter inserts a newline. Replaces the
 * single-line TextInput inside the composer while keeping label/ARIA parity.
 * Growth + key handling make it a distinct component (SRP) rather than a flag on
 * TextInput. Logic is factored into pure helpers so it tests without a DOM.
 */
export const composerInputVariants = cva("rxp-composer", {
  variants: {
    busy: { true: "rxp-composer--busy", false: "" },
  },
  defaultVariants: { busy: false },
});

export type ComposerIntent = "submit" | "newline" | "none";

/** Enter ⇒ submit, Shift+Enter ⇒ newline, everything else (incl. IME) ⇒ none. */
export function composerKeyIntent(e: {
  key: string;
  shiftKey: boolean;
  isComposing?: boolean;
}): ComposerIntent {
  if (e.key !== "Enter" || e.isComposing) return "none";
  return e.shiftKey ? "newline" : "submit";
}

/** Clamp measured content height to [minRows, maxRows]; flag when it overflows. */
export function clampHeight(
  contentPx: number,
  rowPx: number,
  minRows: number,
  maxRows: number,
): { heightPx: number; scroll: boolean } {
  const max = maxRows * rowPx;
  const min = minRows * rowPx;
  return { heightPx: Math.min(Math.max(contentPx, min), max), scroll: contentPx > max };
}

export interface ComposerInputProps extends VariantProps<typeof composerInputVariants> {
  id?: string;
  value?: string;
  placeholder?: string;
  ariaLabel: string;
  disabled?: boolean;
  minRows?: number;
  maxRows?: number;
  className?: string;
  onChange?: (event: React.ChangeEvent<HTMLTextAreaElement>) => void;
  onSubmit?: () => void;
}

export const ComposerInput = forwardRef<HTMLTextAreaElement, ComposerInputProps>(
  function ComposerInput(
    {
      id,
      value = "",
      placeholder,
      ariaLabel,
      disabled,
      busy = false,
      minRows = 1,
      maxRows = 8,
      className,
      onChange,
      onSubmit,
    },
    ref,
  ) {
    const innerRef = useRef<HTMLTextAreaElement | null>(null);

    const resize = useCallback(
      (el: HTMLTextAreaElement) => {
        el.style.height = "auto";
        const rowPx = parseFloat(getComputedStyle(el).lineHeight) || 24;
        const { heightPx, scroll } = clampHeight(el.scrollHeight, rowPx, minRows, maxRows);
        el.style.height = `${heightPx}px`;
        el.style.overflowY = scroll ? "auto" : "hidden";
      },
      [minRows, maxRows],
    );

    // Re-clamp whenever the controlled value changes (host resets on submit, etc.).
    useLayoutEffect(() => {
      if (innerRef.current) resize(innerRef.current);
    }, [value, resize]);

    return (
      <textarea
        id={id}
        ref={(node) => {
          innerRef.current = node;
          if (typeof ref === "function") ref(node);
          else if (ref) ref.current = node;
        }}
        className={cn(composerInputVariants({ busy }), className)}
        value={value}
        placeholder={placeholder}
        aria-label={ariaLabel}
        disabled={disabled}
        rows={minRows}
        onChange={(e) => {
          resize(e.currentTarget);
          onChange?.(e);
        }}
        onKeyDown={(e) => {
          if (composerKeyIntent(e) === "submit") {
            e.preventDefault();
            onSubmit?.();
          }
        }}
      />
    );
  },
);
