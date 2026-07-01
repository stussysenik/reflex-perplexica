## ADDED Requirements

### Requirement: Compiled prompt programs

The classifier, action planner, and answer synthesizer SHALL be implemented as DSPy
programs with declared signatures, and their compiled artifacts SHALL be reproducible
build outputs rather than ad-hoc inline prompt strings.

#### Scenario: Synthesizer is a compiled DSPy program

- **WHEN** answer synthesis runs
- **THEN** it invokes a DSPy program with a declared input/output signature, not a
  hand-concatenated prompt string

### Requirement: Graph-orchestrated synthesis

Answer synthesis SHALL be orchestrated as a LangGraph graph (plan → gather → draft →
cite → verify) executing within the workflow, using LangChain LLM/tool/document
abstractions.

#### Scenario: Citation node runs before completion

- **WHEN** the synthesis graph produces a draft answer
- **THEN** the `cite` node attaches source references to claims before the graph reaches
  its terminal node

### Requirement: Typed structured answer blocks

Answers SHALL be emitted as a sequence of Pydantic-typed blocks — `TextBlock`,
`SourceBlock`, `SuggestionBlock`, `WidgetBlock`, `ResearchBlock` — and every block SHALL
validate against its schema before being sent to the client.

#### Scenario: Invalid block is rejected

- **WHEN** synthesis attempts to emit a block missing a required field
- **THEN** Pydantic validation fails and the malformed block is not streamed to the client

### Requirement: Incremental streaming with citations

Answer blocks SHALL stream incrementally to the client as they are produced, and text
claims SHALL carry inline references to `SourceBlock` entries so every answer is
source-traceable.

#### Scenario: Sources arrive with the answer

- **WHEN** a text answer references material from a retrieved document
- **THEN** the corresponding `SourceBlock` is present in the stream and the text block
  references it by id

#### Scenario: Blocks render as they stream

- **WHEN** the first text tokens are produced while later research continues
- **THEN** the client renders the partial answer without waiting for the full response
