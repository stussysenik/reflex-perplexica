/* oxlint-disable jsx-a11y/prefer-tag-over-role, jsx-a11y/no-noninteractive-element-to-interactive-role, jsx-a11y/click-events-have-key-events
   -- This file implements the WAI-ARIA APG combobox pattern: a filterable command
   list with aria-activedescendant. No native element (<dialog>, <select>, <option>)
   can express it, and keyboard interaction correctly lives on the combobox input,
   not on the visually-highlighted options. */
import { Fragment, useEffect, useMemo, useRef, useState } from "react";
import type { KeyboardEvent as ReactKeyboardEvent } from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "../lib/cn.js";

/**
 * Global command palette (⌘K / Ctrl-K). Controlled: the host owns `open` and the
 * command list; the palette owns only ephemeral filter/highlight state. It also
 * registers the global hotkey itself so mounting it in the app shell is the whole
 * integration — no separate listener wiring.
 */
export const commandPaletteVariants = cva("rxp-palette", {
  variants: {
    size: { md: "rxp-palette--md", lg: "rxp-palette--lg" },
  },
  defaultVariants: { size: "md" },
});

export interface CommandItem {
  id: string;
  label: string;
  hint?: string;
  group?: string;
}

/** Case-insensitive substring match on label + hint, preserving input order. */
export function filterCommands(commands: CommandItem[], query: string): CommandItem[] {
  const q = query.trim().toLowerCase();
  if (!q) return commands;
  return commands.filter(
    (c) => c.label.toLowerCase().includes(q) || (c.hint ?? "").toLowerCase().includes(q),
  );
}

/** Wrap-around index stepping for ArrowUp/ArrowDown over `length` options. */
export function cycleIndex(current: number, delta: number, length: number): number {
  if (length === 0) return -1;
  return (((current + delta) % length) + length) % length;
}

export interface CommandPaletteProps extends VariantProps<typeof commandPaletteVariants> {
  open: boolean;
  commands: CommandItem[];
  placeholder?: string;
  onOpen?: () => void;
  onClose?: () => void;
  onSelect?: (id: string) => void;
  className?: string;
}

export function CommandPalette({
  open,
  commands,
  placeholder = "Type a command or search…",
  onOpen,
  onClose,
  onSelect,
  size = "md",
  className,
}: CommandPaletteProps) {
  const [query, setQuery] = useState("");
  const [active, setActive] = useState(0);
  const inputRef = useRef<HTMLInputElement>(null);
  const restoreRef = useRef<HTMLElement | null>(null);

  const visible = useMemo(() => filterCommands(commands, query), [commands, query]);
  const activeItem = visible[active];

  // Global hotkey: ⌘K/Ctrl-K toggles; the palette is mounted once in the shell.
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        (open ? onClose : onOpen)?.();
      }
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [open, onOpen, onClose]);

  // Open: remember the focus origin, reset filter state, focus the input.
  // Close: hand focus back to where the user was.
  useEffect(() => {
    if (open) {
      restoreRef.current = document.activeElement as HTMLElement | null;
      setQuery("");
      setActive(0);
      inputRef.current?.focus();
    } else {
      restoreRef.current?.focus?.();
      restoreRef.current = null;
    }
  }, [open]);

  if (!open) return null;

  const select = (id: string) => onSelect?.(id);

  const onInputKey = (e: ReactKeyboardEvent<HTMLInputElement>) => {
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      setActive((i) => cycleIndex(i, e.key === "ArrowDown" ? 1 : -1, visible.length));
    } else if (e.key === "Enter" && activeItem) {
      e.preventDefault();
      select(activeItem.id);
    } else if (e.key === "Escape") {
      e.preventDefault();
      onClose?.();
    } else if (e.key === "Tab") {
      e.preventDefault(); // single-field dialog: focus stays on the combobox
    }
  };

  let lastGroup: string | undefined;
  return (
    <div
      className={cn(commandPaletteVariants({ size }), className)}
      role="presentation"
      onMouseDown={(e) => {
        if (e.target === e.currentTarget) onClose?.();
      }}
    >
      <div className="rxp-palette__panel" role="dialog" aria-modal="true" aria-label="Command palette">
        <input
          ref={inputRef}
          className="rxp-palette__input"
          type="text"
          role="combobox"
          aria-expanded="true"
          aria-controls="rxp-palette-listbox"
          aria-activedescendant={activeItem ? `rxp-palette-option-${activeItem.id}` : undefined}
          aria-label="Command palette"
          placeholder={placeholder}
          value={query}
          onChange={(e) => {
            setQuery(e.target.value);
            setActive(0);
          }}
          onKeyDown={onInputKey}
        />
        <ul className="rxp-palette__list" id="rxp-palette-listbox" role="listbox" aria-label="Commands">
          {visible.length === 0 ? (
            <li className="rxp-palette__empty" role="presentation">
              No matching commands
            </li>
          ) : (
            visible.map((c, i) => {
              const header =
                c.group && c.group !== lastGroup ? (
                  <li className="rxp-palette__group" role="presentation">
                    {c.group}
                  </li>
                ) : null;
              lastGroup = c.group ?? lastGroup;
              return (
                <Fragment key={c.id}>
                  {header}
                  <li
                    id={`rxp-palette-option-${c.id}`}
                    className="rxp-palette__option"
                    role="option"
                    aria-selected={i === active}
                    data-active={i === active ? "true" : "false"}
                    onMouseEnter={() => setActive(i)}
                    onMouseDown={(e) => e.preventDefault()}
                    onClick={() => select(c.id)}
                  >
                    <span className="rxp-palette__label">{c.label}</span>
                    {c.hint ? <span className="rxp-palette__hint">{c.hint}</span> : null}
                  </li>
                </Fragment>
              );
            })
          )}
        </ul>
      </div>
    </div>
  );
}
