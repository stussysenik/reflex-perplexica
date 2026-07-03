import { Loading as CarbonLoading } from "@carbon/react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "../lib/cn.js";

/** `size` selects Carbon's compact spinner (`sm`) vs the default (`md`). */
export const loadingVariants = cva("rxp-loading", {
  variants: {
    size: { sm: "rxp-loading--sm", md: "rxp-loading--md" },
  },
  defaultVariants: { size: "md" },
});

export interface LoadingProps extends VariantProps<typeof loadingVariants> {
  /** Whether the spinner is animating. */
  active?: boolean;
  withOverlay?: boolean;
  description?: string;
  className?: string;
}

export function Loading({
  size = "md",
  active = true,
  withOverlay = false,
  description = "Loading",
  className,
}: LoadingProps) {
  return (
    <CarbonLoading
      small={size === "sm"}
      active={active}
      withOverlay={withOverlay}
      description={description}
      className={cn(loadingVariants({ size }), className)}
    />
  );
}
