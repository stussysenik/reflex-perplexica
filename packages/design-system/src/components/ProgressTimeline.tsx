import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "../lib/cn.js";

/**
 * Live research progress: the ordered substeps with stage attribution and
 * elapsed time, plus an ETA against the mode budget. `state="error"` renders the
 * failing stage. While active but stepless it shows a skeleton and the current
 * phase, so the surface is never blank. Presentational only — the host feeds it
 * the streamed events.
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
  phaseLabel?: string; // current phase, shown on the skeleton before the first substep
  className?: string;
}

function fmt(ms: number): string {
  return `${(ms / 1000).toFixed(1)}s`;
}

/** Skeleton shows while the timeline is running but no substep has arrived yet. */
export function isSkeleton(state: string | null | undefined, stepCount: number): boolean {
  return state === "running" && stepCount === 0;
}

/** The most recent step is the active one; -1 when there are no steps. */
export function activeStepIndex(stepCount: number): number {
  return stepCount > 0 ? stepCount - 1 : -1;
}

export function ProgressTimeline({
  steps,
  etaLabel,
  state = "running",
  phaseLabel,
  className,
}: ProgressTimelineProps) {
  if (isSkeleton(state, steps.length)) {
    return (
      <div
        className={cn(progressTimelineVariants({ state }), "rxp-progress--skeleton", className)}
        aria-live="polite"
        aria-busy="true"
      >
        <div className="rxp-progress__phase">{phaseLabel || "Starting research…"}</div>
        <div className="rxp-progress__skeleton">
          <div className="rxp-progress__skeleton-row" />
          <div className="rxp-progress__skeleton-row" />
          <div className="rxp-progress__skeleton-row" />
        </div>
      </div>
    );
  }

  // Append-only stream; a stage+ordinal key is stable and unique per render.
  const active = activeStepIndex(steps.length);
  const keyed = steps.map((step, i) => ({ step, key: `${step.stage}-${i}`, isActive: i === active }));
  return (
    <ol className={cn(progressTimelineVariants({ state }), className)} aria-live="polite">
      {keyed.map(({ step, key, isActive }) => (
        <li
          key={key}
          className="rxp-progress__step"
          data-stage={step.stage}
          data-active={isActive ? "true" : "false"}
        >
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
