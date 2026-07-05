# product-surface Delta

## ADDED Requirements

### Requirement: Continuous streamed text reveal
Streamed answer text SHALL render as a continuous word-by-word reveal — newly arrived words animate in with a brief fade/blur (~150 ms) at a fixed commit cadence decoupled from the server polling interval — and once streaming ends the answer SHALL render as plain text with no animation wrappers remaining in the DOM; under `prefers-reduced-motion` words commit instantly without animation.

#### Scenario: Polling lump reads as continuous text

- **WHEN** a 250 ms poll delivers a multi-sentence chunk of answer text
- **THEN** the words appear progressively at a steady cadence with a fade/blur reveal rather than as one instant block

#### Scenario: Zero animation debris after stream

- **WHEN** the streaming turn completes
- **THEN** the rendered answer contains no per-word animation spans and inline citations remain interactive

#### Scenario: Reduced motion honored

- **WHEN** the visitor has `prefers-reduced-motion: reduce`
- **THEN** streamed text appears without reveal animation

### Requirement: Conversation scroll behavior
The active conversation SHALL auto-follow streamed content while the visitor is at the bottom, SHALL stop following the moment the visitor scrolls upward, SHALL resume following when they return to the bottom, and SHALL show a floating scroll-to-bottom control whenever the visitor is scrolled away from the bottom during streaming.

#### Scenario: Reading upward during a stream

- **WHEN** a visitor scrolls up while an answer is streaming
- **THEN** the view stops auto-scrolling and their reading position is preserved as content continues to arrive

#### Scenario: Scroll-to-bottom affordance

- **WHEN** a visitor is scrolled away from the bottom during streaming and activates the floating scroll-to-bottom control
- **THEN** the view returns to the bottom and resumes auto-following

### Requirement: Stop generation
A visible Stop control SHALL be available while a research turn is running — the composer's send control morphs into Stop with an animated icon swap — and activating it SHALL end the turn early while keeping all partial output as the persisted answer.

#### Scenario: Stop mid-stream keeps partial answer

- **WHEN** a visitor activates Stop while an answer is streaming
- **THEN** the UI acknowledges within one poll cycle, the workflow finishes early, and the partial answer with its sources is persisted as the turn's result

#### Scenario: Send and Stop swap is animated

- **WHEN** streaming starts or stops
- **THEN** the composer button cross-fades between send and stop icons (opacity/scale/blur, ~180 ms) rather than swapping instantly

### Requirement: Turn regeneration
The last assistant turn SHALL offer a Regenerate action that discards that turn's answer and re-runs research for the same query as a fresh workflow attempt, disabled while a turn is already streaming.

#### Scenario: Regenerate the last answer

- **WHEN** a visitor activates Regenerate on the most recent answer
- **THEN** that answer is removed, a new research run starts for the same query, and the new answer streams in its place

#### Scenario: Regenerate gated while streaming

- **WHEN** an answer is currently streaming
- **THEN** the Regenerate action is disabled

### Requirement: Multiline composer
The query composer SHALL be a multiline auto-growing input — growing from one line up to a bounded height before scrolling internally — where Enter submits and Shift+Enter inserts a newline.

#### Scenario: Long question grows the composer

- **WHEN** a visitor types a query longer than one line
- **THEN** the composer grows with the content up to its maximum height, then scrolls internally

#### Scenario: Enter submits, Shift+Enter breaks line

- **WHEN** the visitor presses Enter without Shift
- **THEN** the query submits; pressing Shift+Enter instead inserts a newline without submitting
