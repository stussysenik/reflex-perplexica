# answer-synthesis (delta)

## ADDED Requirements

### Requirement: Two-lane model routing

The system SHALL route LLM calls across two configured lanes — an instant lane for latency-critical calls (query classification, follow-up suggestion generation, and speed-mode synthesis) and a quality lane for balanced- and quality-mode synthesis — with the instant lane degrading gracefully to the quality lane when unconfigured or unavailable.

#### Scenario: Latency-critical calls use the instant lane

- **GIVEN** an instant lane is configured (API key and model present)
- **WHEN** the workflow classifies a query, generates follow-up suggestions, or synthesizes in speed mode
- **THEN** those LLM calls are served by the instant-lane model
- **AND** balanced- and quality-mode synthesis calls are served by the quality-lane model

#### Scenario: Missing instant lane falls back silently

- **GIVEN** no instant-lane API key is configured
- **WHEN** any latency-critical call is made
- **THEN** the call is served by the quality lane
- **AND** the request completes without error or user-visible degradation notice

#### Scenario: Lanes are independently configurable

- **GIVEN** environment configuration for both lanes
- **WHEN** the operator changes the instant-lane model or endpoint
- **THEN** quality-lane behavior is unaffected and no code change is required
