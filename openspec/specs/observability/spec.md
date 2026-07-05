# observability Specification

## Purpose
TBD - created by archiving change complete-perplexica-parity. Update Purpose after archive.
## Requirements
### Requirement: Traced LLM and tool calls

Every LLM call and search/tool action SHALL emit a trace to both LangSmith and Langfuse, capturing inputs, outputs, latency, and token/cost where available.

#### Scenario: A query produces traces in both backends

- **WHEN** a research query completes
- **THEN** a corresponding trace tree appears in both LangSmith and Langfuse containing the classifier, search actions, and synthesis calls

#### Scenario: Failed call is traced

- **WHEN** an LLM call errors
- **THEN** the error is recorded on its span rather than silently dropped

### Requirement: Workflow correlation

Traces SHALL carry the Temporal workflow and run identifiers so a single research run can be inspected end-to-end across activities in either backend.

#### Scenario: Trace carries workflow identity

- **WHEN** a research workflow runs
- **THEN** its emitted spans carry the workflow/run id enabling end-to-end correlation of that run's steps

### Requirement: Tracing degrades gracefully

If an observability backend is unavailable, research SHALL continue to complete, and tracing failures SHALL NOT fail the user-facing request.

#### Scenario: Observability backend down

- **WHEN** Langfuse is unreachable during a query
- **THEN** the query still returns a complete answer and the tracing failure is logged, not surfaced to the user

