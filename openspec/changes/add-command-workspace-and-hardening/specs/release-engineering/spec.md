# release-engineering (delta)

## ADDED Requirements

### Requirement: Semantic versioning from conventional commits

Releases SHALL be produced automatically by semantic-release from conventional-commit history: the version number, git tag, and changelog entry are derived from commit types (fix → patch, feat → minor, breaking change → major) with no manual version editing.

#### Scenario: Feature commit produces a minor release

- **GIVEN** the repository is at version 1.1.0 with a green main branch
- **WHEN** a `feat:` commit lands on main and the release workflow runs
- **THEN** version 1.2.0 is tagged with a generated changelog entry
- **AND** no file in the repository required a hand-edited version bump

### Requirement: CI quality gates

Every push and pull request SHALL run the full check pipeline — oxlint, TypeScript typecheck, vitest, ruff, mypy, and pytest — and a release SHALL only be produced from a commit where that pipeline passed.

#### Scenario: Red pipeline blocks release

- **GIVEN** a commit on main with a failing check (any of lint, typecheck, or tests)
- **WHEN** CI completes
- **THEN** the pipeline reports failure and the release job does not run
