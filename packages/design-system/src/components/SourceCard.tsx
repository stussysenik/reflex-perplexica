import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "../lib/cn.js";

/**
 * A numbered source in the sources panel. `state="highlighted"` is set when the
 * user activates the matching `[n]` marker so the card can flash/scroll into view.
 */
export const sourceCardVariants = cva("rxp-source-card", {
  variants: {
    state: {
      default: "rxp-source-card--default",
      highlighted: "rxp-source-card--highlighted",
    },
  },
  defaultVariants: { state: "default" },
});

export interface SourceCardProps extends VariantProps<typeof sourceCardVariants> {
  index: number;
  title: string;
  url: string;
  snippet?: string;
  className?: string;
}

function hostOf(url: string): string {
  try {
    return new URL(url).hostname.replace(/^www\./, "");
  } catch {
    return url;
  }
}

export function SourceCard({
  index,
  title,
  url,
  snippet,
  state = "default",
  className,
}: SourceCardProps) {
  return (
    <article
      className={cn(sourceCardVariants({ state }), className)}
      id={`source-${index}`}
      data-source-index={index}
    >
      <span className="rxp-source-card__index" aria-hidden="true">
        {index}
      </span>
      <a className="rxp-source-card__link" href={url} target="_blank" rel="noreferrer">
        <span className="rxp-source-card__meta">
          <img
            className="rxp-source-card__favicon"
            src={`https://icons.duckduckgo.com/ip3/${hostOf(url)}.ico`}
            alt=""
            width={16}
            height={16}
            loading="lazy"
            referrerPolicy="no-referrer"
            onError={(e) => {
              e.currentTarget.style.visibility = "hidden";
            }}
          />
          <span className="rxp-source-card__host">{hostOf(url)}</span>
        </span>
        <span className="rxp-source-card__title">{title}</span>
      </a>
      {snippet ? <p className="rxp-source-card__snippet">{snippet}</p> : null}
    </article>
  );
}
