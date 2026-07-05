# design-system Specification

## Purpose
TBD - created by archiving change complete-perplexica-parity. Update Purpose after archive.
## Requirements
### Requirement: Wrapped Carbon component library

The system SHALL provide a `packages/design-system` React/TypeScript package that wraps `@carbon/react` primitives with CVA variants, bound into Reflex as custom components, and it SHALL include the parity component set: CitedText, SourceCard, SuggestionChips, WidgetCard, ProgressTimeline, ActionBar, FileUploader, and ModeSelector alongside the existing primitives.

#### Scenario: Wrapped component renders through Reflex

- **WHEN** a Reflex page uses a wrapped component with a CVA variant prop
- **THEN** the compiled frontend renders the Carbon-based component with the CVA-resolved class list, interactive in the browser

#### Scenario: Variant typing is enforced

- **WHEN** a component is invoked with a variant value outside its CVA definition
- **THEN** TypeScript type-checking of `packages/design-system` fails at build time

### Requirement: Deterministic FSM-driven interactions

Stateful interactive widgets SHALL be driven by explicit XState machines — search-mode selector, streaming-answer view, and upload flow — where every visual state corresponds to a named machine state and impossible states are unreachable by construction, with machine transitions unit-tested.

#### Scenario: Streaming-answer phases

- **WHEN** an answer stream moves from classifying to researching to answering to done
- **THEN** the streaming-answer machine visits those states in order and never renders two phases simultaneously

#### Scenario: Upload machine gates the composer

- **WHEN** an attached file is still in the uploading or processing state
- **THEN** the machine exposes that state so the UI shows progress and prevents premature research over the file

### Requirement: Responsive, installable PWA shell

The application shell SHALL be responsive at 320, 768, 1024, and 1440 px with no horizontal overflow, SHALL present persistent navigation with safe-area insets, and SHALL be installable as a PWA with a valid manifest and an offline app shell.

#### Scenario: No horizontal overflow at 320px

- **WHEN** the app is rendered at a 320px viewport width
- **THEN** no element causes horizontal scrolling and all primary actions remain reachable

#### Scenario: Installable PWA

- **WHEN** the app is loaded over HTTPS in a supporting browser
- **THEN** a valid web app manifest and service worker are served and the browser offers installation

### Requirement: WCAG-AA accessibility and reduced motion

The UI SHALL meet WCAG 2.1 AA — contrast ≥ 4.5:1 for body text, full keyboard operability with visible focus order, screen-reader labels on all controls — and SHALL honor `prefers-reduced-motion` by suppressing non-essential animation.

#### Scenario: Keyboard-only research session

- **WHEN** a user operates the app with keyboard only
- **THEN** they can focus the composer, submit a query, activate citations, and reach every source and action-bar control via visible focus order

#### Scenario: Reduced motion respected

- **WHEN** the OS setting `prefers-reduced-motion: reduce` is active
- **THEN** entrance and stagger animations are suppressed and content appears without motion

