import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "../lib/cn.js";

/**
 * Live research progress: the ordered substeps with stage attribution and
 * elapsed time, plus an ETA against the mode budget. `state="error"` renders the
 * failing stage. Presentational only — the host feeds it the streamed events.
 */
export const progressTimelineVariants = cva("rxp-progress", {
  variants: {
    state: {
      running: "rxp-progress--running",
      done: "rxp-progress--done",
      error: "rxp-progress--error",
    },
  },
  defaultVariants: { state: "running" },
});

export interface ProgressStep {
  stage: string; // classifier | research | answer
  label: string; // human substep, e.g. "reading example.com"
  elapsedMs: number;
}

export interface ProgressTimelineProps extends VariantProps<typeof progressTimelineVariants> {
  steps: ProgressStep[];
  etaLabel?: string; // e.g. "~9s left"
  className?: string;
}

function fmt(ms: number): string {
  return `${(ms / 1000).toFixed(1)}s`;
}

export function ProgressTimeline({
  steps,
  etaLabel,
  state = "running",
  className,
}: ProgressTimelineProps) {
  // Append-only stream; a stage+ordinal key is stable and unique per render.
  const keyed = steps.map((step, i) => ({ step, key: `${step.stage}-${i}` }));
  return (
    <ol className={cn(progressTimelineVariants({ state }), className)} aria-live="polite">
      {keyed.map(({ step, key }) => (
        <li key={key} className="rxp-progress__step" data-stage={step.stage}>
          <span className="rxp-progress__stage">{step.stage}</span>
          <span className="rxp-progress__label">{step.label}</span>
          <span className="rxp-progress__elapsed">{fmt(step.elapsedMs)}</span>
        </li>
      ))}
      {etaLabel && state === "running" ? (
        <li className="rxp-progress__eta">{etaLabel}</li>
      ) : null}
    </ol>
  );
}
