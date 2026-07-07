# design-system Delta

## ADDED Requirements

### Requirement: Progress timeline skeleton and step motion

The ProgressTimeline component SHALL render a loading skeleton state when it is active
but has no substeps yet, and SHALL animate each substep as a discrete entering step with
the active step visually distinguished, using the shared motion vocabulary
(transform/opacity/filter only) so no new animation dependency is introduced; all motion
SHALL collapse to a near-instant, non-animated presentation under
`prefers-reduced-motion: reduce`.

#### Scenario: Skeleton before first substep

- **WHEN** the timeline is rendered in the running state with an empty steps list
- **THEN** it shows a skeleton placeholder and the phase label rather than an empty
  element

#### Scenario: Step entrance motion

- **WHEN** a new substep is appended to the steps list
- **THEN** that step enters with the shared step motion and the most recent step is
  marked as active

#### Scenario: Reduced motion collapses step motion

- **WHEN** the viewer has `prefers-reduced-motion: reduce`
- **THEN** substeps appear without entrance animation
