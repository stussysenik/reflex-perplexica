## ADDED Requirements

### Requirement: Wrapped Carbon component library

The system SHALL provide a `packages/design-system` React/TypeScript package that
wraps `@carbon/react` primitives with `class-variance-authority` (CVA) variants, and
Reflex SHALL bind these as custom components so they render in the compiled frontend.

#### Scenario: Carbon button renders through Reflex

- **WHEN** a Reflex page uses the wrapped `Button` component with `variant="primary"`
- **THEN** the compiled frontend renders a `@carbon/react` button with the CVA-resolved
  class list and the component is interactive in the browser

#### Scenario: Variant typing is enforced

- **WHEN** a component is invoked with a variant value outside its CVA definition
- **THEN** TypeScript type-checking of `packages/design-system` fails at build time

### Requirement: Deterministic FSM-driven interactions

Stateful interactive widgets SHALL be driven by explicit XState machines (search-mode
selector, streaming-answer view, upload flow); every visual state SHALL correspond to a
named machine state, and impossible states SHALL be unreachable by construction.

#### Scenario: Search-mode machine transitions

- **WHEN** the user switches search mode from `speed` to `quality`
- **THEN** the search-mode machine transitions to the `quality` state and the UI
  reflects only that state's presentation

#### Scenario: Streaming-answer phases

- **WHEN** an answer stream moves from classifying to researching to answering to done
- **THEN** the streaming-answer machine visits `classifying → researching → answering →
  done` in order and never renders two phases simultaneously

### Requirement: Responsive, native-PWA-feel shell

The application shell SHALL be responsive at 320px, 768px, 1024px, and 1440px, SHALL be
installable as a PWA with an offline app shell, and SHALL present a native-app-like
layout (persistent nav, safe-area insets, no horizontal scroll).

#### Scenario: No horizontal overflow at 320px

- **WHEN** the app is rendered at a 320px viewport width
- **THEN** no element causes horizontal scrolling and all primary actions remain reachable

#### Scenario: Installable PWA

- **WHEN** the app is loaded over HTTPS in a supporting browser
- **THEN** a valid web app manifest and service worker are served and the browser offers
  installation

### Requirement: WCAG-AA accessibility and reduced motion

The UI SHALL meet WCAG 2.1 AA (contrast ≥ 4.5:1 for body text, keyboard-navigable,
screen-reader labelled) and SHALL honor `prefers-reduced-motion` by disabling non-essential
animation.

#### Scenario: Keyboard-only search

- **WHEN** a user operates the app with keyboard only
- **THEN** they can focus the query input, submit a search, and reach every result and
  source via visible focus order

#### Scenario: Reduced motion respected

- **WHEN** the OS setting `prefers-reduced-motion: reduce` is active
- **THEN** entrance/stagger animations are suppressed and content appears without motion
