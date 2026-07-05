# design-system Delta

## ADDED Requirements

### Requirement: Streaming and composer primitives
The design-system package SHALL provide the streaming-experience primitives — CitedText with a `streaming` word-reveal mode, a StickToBottom scroll container with user-scroll unlock and a scroll-to-bottom control, an auto-growing multiline ComposerInput with Enter/Shift+Enter semantics, and an animated icon-swap control — each typed, bound into Reflex, and covered by component tests.

#### Scenario: Streaming CitedText tears down cleanly

- **WHEN** CitedText renders with `streaming` true and the stream then ends
- **THEN** words reveal with fade/blur while streaming and the final DOM contains only plain text nodes with working citation chips

#### Scenario: StickToBottom respects the user

- **WHEN** content grows while the user is at the bottom, and then the user scrolls up
- **THEN** the container follows growth while stuck and stops following after the upward scroll, exposing its stuck state to the scroll-to-bottom control

#### Scenario: ComposerInput key semantics

- **WHEN** Enter is pressed without Shift in ComposerInput
- **THEN** the submit callback fires; with Shift held a newline is inserted instead

### Requirement: Motion vocabulary
The design system SHALL define a single motion vocabulary applied across the product: an enter recipe (opacity + blur(4px) + 8 px rise, ~450 ms, ease-out curve, optional stagger), subtler exits (~180 ms, opacity + blur only), animated icon swaps (~180 ms opacity/scale/blur cross-fade), 150 ms hovers, animation restricted to transform/opacity/filter, tabular numerals on live counters, `text-wrap: pretty` on answer prose — with all motion collapsing to near-instant opacity changes under `prefers-reduced-motion`.

#### Scenario: Message and card entrances share the recipe

- **WHEN** an answer container, source cards, or suggestion chips mount
- **THEN** they animate in with the shared enter recipe, cards and chips staggered by 60–100 ms steps

#### Scenario: Live counters do not jitter

- **WHEN** the progress ETA or elapsed label updates each poll
- **THEN** digits render with tabular numerals so the label width stays stable

#### Scenario: Reduced motion collapses the vocabulary

- **WHEN** the visitor has `prefers-reduced-motion: reduce`
- **THEN** entrances, exits, and icon swaps render as near-instant opacity changes with no translation or blur
