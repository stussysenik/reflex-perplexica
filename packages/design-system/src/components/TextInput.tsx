import { forwardRef } from "react";
import { TextInput as CarbonTextInput } from "@carbon/react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "../lib/cn.js";

/** Size is the one CVA axis; it drives Carbon's `size` and a layered class hook. */
export const textInputVariants = cva("rxp-text-input", {
  variants: {
    size: {
      sm: "rxp-text-input--sm",
      md: "rxp-text-input--md",
      lg: "rxp-text-input--lg",
    },
  },
  defaultVariants: { size: "lg" },
});

export interface TextInputProps extends VariantProps<typeof textInputVariants> {
  id: string;
  labelText: string;
  placeholder?: string;
  value?: string;
  disabled?: boolean;
  /** Visually hide the label while keeping it for screen readers. */
  hideLabel?: boolean;
  className?: string;
  onChange?: (event: React.ChangeEvent<HTMLInputElement>) => void;
  /** Fired on Enter — a single-line input's Enter means submit. */
  onSubmit?: () => void;
}

export const TextInput = forwardRef<HTMLInputElement, TextInputProps>(
  function TextInput({ size = "lg", className, hideLabel, onSubmit, ...props }, ref) {
    return (
      <CarbonTextInput
        ref={ref}
        size={size ?? "lg"}
        hideLabel={hideLabel}
        className={cn(textInputVariants({ size }), className)}
        onKeyDown={(e: React.KeyboardEvent<HTMLInputElement>) => {
          if (e.key === "Enter" && onSubmit) {
            e.preventDefault();
            onSubmit();
          }
        }}
        {...props}
      />
    );
  },
);
