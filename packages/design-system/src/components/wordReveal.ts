/**
 * Word-reveal model (D3) — the pure logic behind CitedText's streaming mode.
 *
 * The server delivers whole-answer snapshots every ~250 ms; this decouples *feel*
 * from that cadence. Text is split losslessly into word tokens; `revealed` counts
 * tokens that have begun their fade/blur, `settled` counts tokens that have
 * finished and become plain text. A steady tick advances `revealed` so one polling
 * lump reads as a continuous reveal; on stream end everything flushes to settled,
 * so no animation wrappers remain. The append-only assumption is guarded: a
 * non-prefix update hard-swaps (instant, no animation).
 *
 * Kept side-effect-free so it unit-tests in node without a DOM (the repo has no
 * jsdom); the React hook in CitedText.tsx just drives these transitions.
 */

export interface RevealState {
  /** Target text split into lossless tokens (join() reproduces the text). */
  readonly words: readonly string[];
  /** Tokens that have begun animating in (0..words.length). */
  readonly revealed: number;
  /** Tokens fully settled into plain text (0..revealed). */
  readonly settled: number;
}

export function initReveal(): RevealState {
  return { words: [], revealed: 0, settled: 0 };
}

/** Split into tokens of "word + trailing spaces" (or a pure whitespace run) so
 *  that `tokens.join("")` is exactly the input — reveal never drops characters. */
export function splitWords(text: string): string[] {
  return text.match(/\S+\s*|\s+/g) ?? [];
}

export function isPrefix(prev: string, next: string): boolean {
  return next.startsWith(prev);
}

/**
 * Fold a new full-text snapshot into the state. When it extends the current text
 * (append-only), newly appended tokens queue up behind `revealed`. When it does
 * not (or `instant` is set — stream ended / reduced motion), everything is
 * revealed and settled at once (hard swap).
 */
export function ingest(state: RevealState, text: string, opts?: { instant?: boolean }): RevealState {
  const words = splitWords(text);
  const prevText = state.words.join("");
  if (opts?.instant || !isPrefix(prevText, text)) {
    return { words, revealed: words.length, settled: words.length };
  }
  return { words, revealed: state.revealed, settled: state.settled };
}

/** Begin animating the next queued token (one commit). */
export function tick(state: RevealState): RevealState {
  if (state.revealed >= state.words.length) return state;
  return { ...state, revealed: state.revealed + 1 };
}

/** Mark tokens up to and including `index` as settled (their animation ended). */
export function settle(state: RevealState, index: number): RevealState {
  const settled = Math.max(state.settled, Math.min(index + 1, state.revealed));
  return { ...state, settled };
}

/** Reveal and settle everything (stream end / reduced motion). */
export function flush(state: RevealState): RevealState {
  return { ...state, revealed: state.words.length, settled: state.words.length };
}

/** The fully-settled prefix — rendered through the normal citation pipeline. */
export function settledText(state: RevealState): string {
  return state.words.slice(0, state.settled).join("");
}

/** Tokens currently animating — rendered as transient spans. */
export function animatingWords(state: RevealState): string[] {
  return state.words.slice(state.settled, state.revealed);
}
