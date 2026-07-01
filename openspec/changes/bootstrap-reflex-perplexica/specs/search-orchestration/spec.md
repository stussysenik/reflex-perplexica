## ADDED Requirements

### Requirement: Durable research workflow

The agentic research loop SHALL execute as a Temporal workflow whose side-effecting
steps are activities with retry and timeout policies. In-flight research state SHALL
NOT depend on any in-memory-only structure and SHALL survive worker process restarts.

#### Scenario: Worker crash mid-research

- **WHEN** a research workflow is executing and its worker process is killed and restarted
- **THEN** the workflow resumes from its last completed activity without losing prior
  results and eventually produces a completed answer

#### Scenario: Activity retry on transient failure

- **WHEN** a `web_search` activity fails with a transient error
- **THEN** Temporal retries it per its retry policy and the workflow does not fail on the
  first transient error

### Requirement: Query classification

The workflow SHALL classify each incoming query before research begins and route it to
the appropriate handling (direct answer, widget, or full research), producing a
Pydantic-typed classification result.

#### Scenario: Query is classified before research

- **WHEN** a query is submitted
- **THEN** a classification activity returns a typed result and the workflow selects its
  path based on that result before invoking any search action

### Requirement: Action registry

The workflow SHALL support the action set `web_search`, `scrape_url`,
`academic_search`, `discussion_search`, `uploads_search`, and `done`, dispatched by the
planner, and SHALL execute independent actions in parallel where the plan permits.

#### Scenario: Parallel web and academic search

- **WHEN** the planner selects both `web_search` and `academic_search` for one iteration
- **THEN** both activities run concurrently and their results are merged into the context
  for the next iteration

#### Scenario: Loop terminates on done

- **WHEN** the planner emits the `done` action
- **THEN** the research loop stops iterating and control passes to answer synthesis

### Requirement: Iteration budget by mode

The workflow SHALL bound its iterations by search mode — `speed`, `balanced`, and
`quality` — and SHALL never exceed the configured maximum for the selected mode
(quality ≤ 25 iterations).

#### Scenario: Speed mode is bounded

- **WHEN** a query runs in `speed` mode
- **THEN** the research loop performs at most the speed-mode iteration count and then
  proceeds to synthesis

### Requirement: SearxNG-backed search providers

Web, academic, and discussion search activities SHALL retrieve results through a
SearxNG-compatible backend, and a provider failure SHALL surface as a retryable
activity error rather than a workflow crash.

#### Scenario: Search backend returns results

- **WHEN** a `web_search` activity queries the SearxNG backend
- **THEN** it returns a typed list of result documents (title, url, snippet) to the workflow
