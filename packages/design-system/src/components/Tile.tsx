import { Tile as CarbonTile } from "@carbon/react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "../lib/cn.js";

/** Density is the CVA axis; result cards use `comfortable`, dense lists `compact`. */
export const tileVariants = cva("rxp-tile", {
  variants: {
    density: {
      comfortable: "rxp-tile--comfortable",
      compact: "rxp-tile--compact",
    },
  },
  defaultVariants: { density: "comfortable" },
});

export interface TileProps extends VariantProps<typeof tileVariants> {
  children?: React.ReactNode;
  className?: string;
}

export function Tile({ density = "comfortable", className, children }: TileProps) {
  return (
    <CarbonTile className={cn(tileVariants({ density }), className)}>
      {children}
    </CarbonTile>
  );
}
