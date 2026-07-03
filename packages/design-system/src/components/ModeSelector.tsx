import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "../lib/cn.js";
import type { SearchMode } from "../machines/searchMode.js";

/**
 * Speed / Balanced / Quality selector — the UI face of `searchModeMachine`.
 * Exactly one mode is active; selecting one dispatches the intent to the host.
 */
export const modeSelectorVariants = cva("rxp-modes", {
  variants: {
    size: { sm: "rxp-modes--sm", md: "rxp-modes--md" },
  },
  defaultVariants: { size: "md" },
});

export interface ModeOption {
  id: SearchMode;
  label: string;
  eta?: string;
}

export interface ModeSelectorProps extends VariantProps<typeof modeSelectorVariants> {
  modes: ModeOption[];
  selected: SearchMode;
  onSelect?: (mode: SearchMode) => void;
  className?: string;
}

export function ModeSelector({
  modes,
  selected,
  onSelect,
  size = "md",
  className,
}: ModeSelectorProps) {
  // Native radios (visually hidden via CSS) give a real, accessible segmented
  // control: keyboard arrow-key selection and screen-reader group semantics for free.
  return (
    <div
      className={cn(modeSelectorVariants({ size }), className)}
      role="radiogroup"
      aria-label="Search mode"
    >
      {modes.map((m) => {
        const active = m.id === selected;
        return (
          <label key={m.id} className="rxp-mode" data-active={active ? "true" : "false"}>
            <input
              type="radio"
              name="search-mode"
              className="rxp-mode__input"
              value={m.id}
              checked={active}
              onChange={() => onSelect?.(m.id)}
            />
            <span className="rxp-mode__label">{m.label}</span>
            {m.eta ? <span className="rxp-mode__eta">{m.eta}</span> : null}
          </label>
        );
      })}
    </div>
  );
}
