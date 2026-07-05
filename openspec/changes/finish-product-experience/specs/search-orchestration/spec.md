# search-orchestration Delta

## ADDED Requirements

### Requirement: Per-turn workflow identity
Each research turn SHALL execute under a workflow ID unique to that turn and attempt — derived from the chat, the triggering user message, and an attempt counter — so follow-up turns start fresh workflows, a page refresh mid-turn reattaches to the running workflow, and regeneration runs as a new attempt without ID collision.

#### Scenario: Follow-up starts a fresh workflow

- **WHEN** a visitor submits a follow-up question in a chat whose previous turn's workflow has completed
- **THEN** a new workflow with a distinct per-turn ID starts and streams a new answer (rather than re-reading the completed workflow's events)

#### Scenario: Refresh reattaches mid-turn

- **WHEN** the page reloads while a turn's workflow is still running
- **THEN** the client reattaches to the same workflow ID and streaming resumes without starting a duplicate run

#### Scenario: Regeneration is a new attempt

- **WHEN** a visitor regenerates the last answer
- **THEN** the re-run executes under the same turn identity with an incremented attempt suffix

### Requirement: Stoppable research runs
The research workflow SHALL accept a stop signal checked between activities; on receipt it SHALL skip remaining stages and exit through its normal completion path, persisting whatever answer content exists at that point.

#### Scenario: Stop signal ends the run early

- **WHEN** the stop signal arrives while research iterations are in progress
- **THEN** the workflow performs no further research or synthesis stages after the current activity and completes with the partial answer persisted

#### Scenario: Stopped run is a completed run

- **WHEN** a workflow is stopped early
- **THEN** it reports the completed (not failed) terminal event and the chat record holds the partial turn
