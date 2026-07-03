import { forwardRef } from "react";
import type { ButtonHTMLAttributes } from "react";
import { Button as CarbonButton } from "@carbon/react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "../lib/cn.js";

/**
 * CVA is the single source of truth for a button's variant → className mapping.
 * The resolved class list is layered onto the underlying `@carbon/react` button,
 * and `variant`/`size` are the type-enforced public API (an out-of-set value is a
 * compile-time error — see the design-system spec's "Variant typing is enforced").
 */
export const buttonVariants = cva("rxp-button", {
  variants: {
    variant: {
      primary: "rxp-button--primary",
      secondary: "rxp-button--secondary",
      tertiary: "rxp-button--tertiary",
      ghost: "rxp-button--ghost",
      danger: "rxp-button--danger",
    },
    size: {
      sm: "rxp-button--sm",
      md: "rxp-button--md",
      lg: "rxp-button--lg",
    },
  },
  defaultVariants: { variant: "primary", size: "md" },
});

/** Our `variant` maps 1:1 onto Carbon's `kind`; `size` onto Carbon's `size`. */
const CARBON_KIND = {
  primary: "primary",
  secondary: "secondary",
  tertiary: "tertiary",
  ghost: "ghost",
  danger: "danger",
} as const;

export interface ButtonProps
  extends Omit<ButtonHTMLAttributes<HTMLButtonElement>, "type">,
    VariantProps<typeof buttonVariants> {
  type?: "button" | "submit" | "reset";
}

export const Button = forwardRef<HTMLButtonElement, ButtonProps>(function Button(
  { variant = "primary", size = "md", className, children, ...props },
  ref,
) {
  const resolvedVariant = variant ?? "primary";
  const resolvedSize = size ?? "md";
  return (
    <CarbonButton
      ref={ref}
      kind={CARBON_KIND[resolvedVariant]}
      size={resolvedSize}
      className={cn(buttonVariants({ variant, size }), className)}
      {...props}
    >
      {children}
    </CarbonButton>
  );
});
