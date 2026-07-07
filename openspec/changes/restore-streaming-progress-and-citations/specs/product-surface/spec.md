# product-surface Delta

## ADDED Requirements

### Requirement: Active-turn streaming surface

While a research turn is running, the UI SHALL render the in-flight answer on a
dedicated active-turn surface driven by the streaming state — not by a persisted
assistant message — hosting the streamed text reveal, the research progress timeline,
the sources panel, and the live action bar; when the turn completes the surface SHALL
hand off to the persisted answer with no duplicated or double-rendered turn.

#### Scenario: Streaming turn renders without a persisted assistant message

- **WHEN** research is running and the last conversation message is the user's query
- **THEN** the streamed answer, progress timeline, and sources render on the active-turn
  surface, independent of whether an assistant message has been persisted yet

#### Scenario: Clean handoff on completion

- **WHEN** the turn finishes and the assistant answer is persisted
- **THEN** the active-turn surface is removed and the completed answer renders in its
  place, with no duplicated turn or leftover streaming controls

## MODIFIED Requirements

### Requirement: Research progress and failure attribution

While research runs, the UI SHALL show the current pipeline phase, concrete substeps
(what is being searched or read), and a live ETA against the mode's budget; the progress
surface SHALL appear immediately when the turn starts — showing a skeleton and the
current phase before the first substep or token arrives — and SHALL remain visible for
the entire streaming window; phase and substep transitions SHALL animate as discrete
steps so the process reads as a system advancing through classify → research → answer;
on failure it SHALL attribute the failing stage and elapsed time.

#### Scenario: Immediate feedback on submit

- **WHEN** a user submits a query and no substep or answer token has arrived yet
- **THEN** the active turn shows the research progress surface with a skeleton and the
  current phase, never a blank answer area

#### Scenario: Live progress with substeps

- **WHEN** the loop is reading a fetched page during a balanced query
- **THEN** the progress view shows the researching phase, the page being read, and time
  remaining against the ~16s budget

#### Scenario: Staged step motion

- **WHEN** the pipeline advances from one substep or phase to the next
- **THEN** the new step animates in as a discrete step and the active step is visually
  distinguished, honoring `prefers-reduced-motion`

#### Scenario: Failure names the stage

- **WHEN** synthesis fails after retries
- **THEN** the UI reports the failure attributed to the answer stage with elapsed time,
  and offers retry

### Requirement: Citation interaction

Inline `[n]` citation markers SHALL be interactive: activating one opens the sources
panel and scrolls to and highlights the corresponding source entry. Each source entry
SHALL expose a stable scroll anchor so activation reliably brings it into view, and this
SHALL work on both the active (streaming) turn and completed turns.

#### Scenario: Click a citation

- **WHEN** a user activates the `[3]` marker in an answer
- **THEN** the sources panel opens with source 3 scrolled into view and highlighted

#### Scenario: Citation on the streaming turn

- **WHEN** a user activates a `[n]` marker while the answer is still streaming
- **THEN** the active-turn sources panel scrolls the matching source into view and
  highlights it
