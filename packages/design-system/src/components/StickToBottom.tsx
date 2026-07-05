import { useCallback, useEffect, useLayoutEffect, useRef, useState } from "react";
import { cn } from "../lib/cn.js";

/**
 * Own the conversation scroll (D4). While "stuck" a ResizeObserver keeps the view
 * pinned to the bottom as content grows; any user upward scroll unsticks and
 * preserves their reading position; returning within ~24 px re-sticks. A floating
 * scroll-to-bottom button appears while unstuck during streaming. Vendoring
 * use-stick-to-bottom would add a dependency for ~80 lines we need exactly; the
 * decision logic is factored into pure helpers so it tests without a DOM.
 */
export const RESTICK_THRESHOLD_PX = 24;

export function isNearBottom(distanceFromBottom: number, threshold = RESTICK_THRESHOLD_PX): boolean {
  return distanceFromBottom <= threshold;
}

/** Next stuck-state: an upward scroll away from the bottom unlocks; reaching the
 *  bottom re-locks; otherwise (e.g. content grows while stuck) it is unchanged. */
export function nextStuck(
  stuck: boolean,
  input: { userScrolledUp: boolean; distanceFromBottom: number; threshold?: number },
): boolean {
  const t = input.threshold ?? RESTICK_THRESHOLD_PX;
  if (isNearBottom(input.distanceFromBottom, t)) return true;
  if (input.userScrolledUp) return false;
  return stuck;
}

export interface StickToBottomProps {
  /** Only show the scroll-to-bottom affordance while a turn is streaming. */
  streaming?: boolean;
  className?: string;
  children: React.ReactNode;
}

function prefersReducedMotion(): boolean {
  return (
    typeof window !== "undefined" &&
    !!window.matchMedia &&
    window.matchMedia("(prefers-reduced-motion: reduce)").matches
  );
}

export function StickToBottom({ streaming = false, className, children }: StickToBottomProps) {
  const viewportRef = useRef<HTMLDivElement | null>(null);
  const contentRef = useRef<HTMLDivElement | null>(null);
  const stuckRef = useRef(true);
  const lastTopRef = useRef(0);
  const programmaticRef = useRef(false);
  const [stuck, setStuck] = useState(true);

  const setStuckState = useCallback((next: boolean) => {
    stuckRef.current = next;
    setStuck(next);
  }, []);

  const scrollToBottom = useCallback(() => {
    const el = viewportRef.current;
    if (!el) return;
    programmaticRef.current = true;
    el.scrollTo({ top: el.scrollHeight, behavior: prefersReducedMotion() ? "auto" : "smooth" });
    setStuckState(true);
  }, [setStuckState]);

  const handleScroll = useCallback(() => {
    const el = viewportRef.current;
    if (!el) return;
    const distanceFromBottom = el.scrollHeight - el.scrollTop - el.clientHeight;
    const userScrolledUp = !programmaticRef.current && el.scrollTop < lastTopRef.current;
    lastTopRef.current = el.scrollTop;
    if (isNearBottom(distanceFromBottom)) programmaticRef.current = false;
    setStuckState(nextStuck(stuckRef.current, { userScrolledUp, distanceFromBottom }));
  }, [setStuckState]);

  // Follow content growth while stuck.
  useLayoutEffect(() => {
    const content = contentRef.current;
    if (!content || typeof ResizeObserver === "undefined") return;
    const observer = new ResizeObserver(() => {
      if (stuckRef.current) scrollToBottom();
    });
    observer.observe(content);
    return () => observer.disconnect();
  }, [scrollToBottom]);

  useEffect(() => {
    const el = viewportRef.current;
    if (!el) return;
    el.addEventListener("scroll", handleScroll, { passive: true });
    return () => el.removeEventListener("scroll", handleScroll);
  }, [handleScroll]);

  return (
    <div className={cn("rxp-stick", className)}>
      <div ref={viewportRef} className="rxp-stick__viewport fyoa-scroll">
        <div ref={contentRef}>{children}</div>
      </div>
      {streaming && !stuck ? (
        <button
          type="button"
          className="rxp-stick__to-bottom"
          aria-label="Scroll to latest"
          onClick={scrollToBottom}
        >
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" aria-hidden="true">
            <path
              d="M12 5v14m0 0l-6-6m6 6l6-6"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          </svg>
        </button>
      ) : null}
    </div>
  );
}
