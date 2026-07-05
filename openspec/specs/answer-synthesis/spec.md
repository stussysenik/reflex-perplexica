# answer-synthesis Specification

## Purpose
TBD - created by archiving change complete-perplexica-parity. Update Purpose after archive.
## Requirements
### Requirement: Compiled prompt programs

The classifier, action planner, answer synthesizer, and suggestion generator SHALL be implemented as DSPy programs with declared signatures, and their compiled artifacts SHALL be reproducible, checked-in build outputs rather than ad-hoc inline prompt strings.

#### Scenario: Synthesizer is a compiled DSPy program

- **WHEN** answer synthesis runs
- **THEN** it invokes a DSPy program with a declared input/output signature, not a hand-concatenated prompt string

### Requirement: Graph-orchestrated synthesis

Answer synthesis SHALL be orchestrated as a LangGraph graph (plan → gather → draft → cite → verify) executing within a single Temporal activity, built on LangChain LLM/document abstractions.

#### Scenario: Citation node runs before completion

- **WHEN** the synthesis graph produces a draft answer
- **THEN** the `cite` node attaches source references to claims before the graph reaches its terminal node

### Requirement: Typed structured answer blocks

Answers SHALL be emitted as a sequence of Pydantic-typed blocks — `TextBlock`, `SourceBlock`, `SuggestionBlock`, `WidgetBlock`, `ResearchBlock` — and every block SHALL validate against its schema before being sent to the client.

#### Scenario: Invalid block is rejected

- **WHEN** synthesis attempts to emit a block missing a required field
- **THEN** Pydantic validation fails and the malformed block is not streamed to the client

### Requirement: Incremental streaming with inline citations

Answer blocks SHALL stream incrementally to the client as they are produced, text SHALL carry inline `[n]` markers resolving to `SourceBlock` entries by order, and every stream event SHALL carry its pipeline stage and elapsed time for progress attribution.

#### Scenario: Blocks render as they stream

- **WHEN** the first text tokens are produced while later verification continues
- **THEN** the client renders the partial answer without waiting for the full response

#### Scenario: Citation resolves to its source

- **WHEN** a streamed text block contains the marker `[2]`
- **THEN** the second source in the stream exists and the marker resolves to it

#### Scenario: Events carry stage attribution

- **WHEN** any stream event is emitted
- **THEN** it includes the producing stage (classifier/research/answer) and elapsed milliseconds

### Requirement: Generated follow-up suggestions

After an answer completes, the system SHALL generate 3–5 follow-up question suggestions grounded in the answer and its sources, and selecting a suggestion SHALL submit it as the next query in the chat.

#### Scenario: Suggestions appear after the answer

- **WHEN** a research answer completes
- **THEN** a suggestion block with 3–5 grounded follow-up questions is streamed and rendered

### Requirement: Live query widgets

Queries classified with a weather, stock, or calculation flag SHALL yield a corresponding `WidgetBlock` with live data (Open-Meteo weather, Stooq quotes, in-process safe calculation), fetched in parallel with research, and widget failure SHALL degrade to omission without affecting the answer.

#### Scenario: Weather widget renders

- **WHEN** a user asks "weather in Berlin tomorrow"
- **THEN** a weather `WidgetBlock` with live forecast data renders alongside the answer

#### Scenario: Widget failure never blocks the answer

- **WHEN** the stock data provider is unreachable for a stock-flagged query
- **THEN** the answer completes normally and no widget is shown

