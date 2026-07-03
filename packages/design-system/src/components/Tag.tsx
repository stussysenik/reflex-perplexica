import { Tag as CarbonTag } from "@carbon/react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "../lib/cn.js";

/**
 * Semantic tag. `variant` maps our intent vocabulary onto Carbon's colour
 * `type`s so callers never hand-pick Carbon palette names — used for search-mode
 * chips, source labels, and status pills.
 */
export const tagVariants = cva("rxp-tag", {
  variants: {
    variant: {
      neutral: "rxp-tag--neutral",
      info: "rxp-tag--info",
      success: "rxp-tag--success",
      warning: "rxp-tag--warning",
      danger: "rxp-tag--danger",
    },
    size: { sm: "rxp-tag--sm", md: "rxp-tag--md" },
  },
  defaultVariants: { variant: "neutral", size: "md" },
});

const CARBON_TYPE = {
  neutral: "gray",
  info: "blue",
  success: "green",
  warning: "warm-gray",
  danger: "red",
} as const;

export interface TagProps extends VariantProps<typeof tagVariants> {
  children?: React.ReactNode;
  className?: string;
}

export function Tag({ variant = "neutral", size = "md", className, children }: TagProps) {
  return (
    <CarbonTag
      type={CARBON_TYPE[variant ?? "neutral"]}
      size={size ?? "md"}
      className={cn(tagVariants({ variant, size }), className)}
    >
      {children}
    </CarbonTag>
  );
}
