import { Children } from "react";
import { cn } from "../lib/cn.js";

/**
 * Animated icon swap (D7) — Send↔Stop, Copy↔Check. Two icons are stacked in one
 * grid cell and cross-faded (opacity + scale + blur, ~180 ms) driven by a
 * `data-state` attribute. CSS transitions only, so a mid-flight swap is
 * interruptible. Takes exactly two children: [primary, secondary].
 */
export type IconSwapState = "primary" | "secondary";

/** The active slot given the `active` flag — the one testable decision here. */
export function iconSwapState(active: boolean): IconSwapState {
  return active ? "secondary" : "primary";
}

export interface IconSwapProps {
  /** false ⇒ show the first child, true ⇒ cross-fade to the second. */
  active?: boolean;
  className?: string;
  children: React.ReactNode;
}

export function IconSwap({ active = false, className, children }: IconSwapProps) {
  const slots = Children.toArray(children).slice(0, 2);
  return (
    <span className={cn("rxp-iconswap", className)} data-state={iconSwapState(active)}>
      {slots.map((child, i) => (
        <span key={i === 0 ? "primary" : "secondary"} className="rxp-iconswap__slot">
          {child}
        </span>
      ))}
    </span>
  );
}
