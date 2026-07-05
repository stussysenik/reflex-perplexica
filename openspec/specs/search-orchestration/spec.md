# search-orchestration Specification

## Purpose
TBD - created by archiving change complete-perplexica-parity. Update Purpose after archive.
## Requirements
### Requirement: Durable research workflow

The agentic research loop SHALL execute as a Temporal workflow whose side-effecting steps are activities with retry and timeout policies, and in-flight research state SHALL survive worker process crashes without depending on any in-memory-only structure.

#### Scenario: Worker crash mid-research

- **WHEN** a research workflow is executing and its worker process is killed and restarted
- **THEN** the workflow resumes from its last completed activity without losing prior results and eventually produces a completed answer

#### Scenario: Activity retry on transient failure

- **WHEN** a `web_search` activity fails with a transient error
- **THEN** Temporal retries it per its retry policy and the workflow does not fail on the first transient error

### Requirement: Query classification and routing

The workflow SHALL classify each query before research begins into a Pydantic-typed result covering at least: skip-search (direct answer), academic and discussion source hints, weather/stock/calculation widget flags, and standalone-follow-up reformulation — and SHALL route accordingly.

#### Scenario: Skip-search query bypasses research

- **WHEN** a query is classified as answerable without search (e.g., a greeting)
- **THEN** the workflow proceeds directly to synthesis without invoking any search action

#### Scenario: Follow-up is reformulated standalone

- **WHEN** a follow-up query depends on chat context ("what about in winter?")
- **THEN** classification produces a standalone reformulation that downstream search actions use

#### Scenario: Classification failure degrades safely

- **WHEN** the classifier LLM call fails after retries
- **THEN** the workflow proceeds with a safe default classification (full research, no widgets) rather than failing the query

### Requirement: Action registry with parallel execution

The workflow SHALL support the planner-dispatched action set `web_search`, `academic_search`, `discussion_search`, `scrape_url`, `uploads_search`, and `done`; independent actions selected in one iteration SHALL execute in parallel; and `uploads_search` SHALL be available to the planner only when the chat has attached uploads.

#### Scenario: Parallel web and academic search

- **WHEN** the planner selects both `web_search` and `academic_search` in one iteration
- **THEN** both activities run concurrently and their merged results feed the next iteration

#### Scenario: Loop terminates on done

- **WHEN** the planner emits the `done` action
- **THEN** the research loop stops iterating and control passes to answer synthesis

#### Scenario: uploads_search gated on attachments

- **WHEN** a chat has no uploaded files
- **THEN** `uploads_search` is not offered to the planner for that query

### Requirement: Per-mode iteration caps and soft time budgets

The workflow SHALL bound research by search mode — hard iteration caps speed=2, balanced=6, quality=25 with soft time budgets of approximately 7s/16s/35s checked before starting each new iteration — and these values SHALL be runtime-editable and persisted, with reset-to-default.

#### Scenario: Speed mode is bounded

- **WHEN** a query runs in `speed` mode
- **THEN** the loop performs at most the configured speed iteration cap and then proceeds to synthesis

#### Scenario: Soft budget stops new iterations

- **WHEN** elapsed research time exceeds the mode's time budget
- **THEN** no new iteration starts and the loop proceeds to synthesis with the context gathered so far

#### Scenario: Edited budget takes effect

- **WHEN** an operator raises the balanced-mode iteration cap in Settings
- **THEN** the next balanced query honors the new cap without a restart

### Requirement: SearxNG-backed search providers

Web, academic, and discussion search activities SHALL retrieve results through the self-hosted SearxNG backend, with academic and discussion variants scoping queries to their domains, and a provider failure SHALL surface as a retryable activity error rather than a workflow crash.

#### Scenario: Search backend returns typed results

- **WHEN** a `web_search` activity queries SearxNG
- **THEN** it returns a typed list of result documents (title, url, snippet) deduplicated by URL

#### Scenario: Discussion search scopes to forums

- **WHEN** `discussion_search` executes
- **THEN** results come from discussion domains (e.g., Reddit, Stack Overflow, Hacker News)

