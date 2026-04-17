# Changelog

All notable changes to this project should be documented in this file.

The format follows Keep a Changelog principles, adapted to the way this repository evolves.

## [Unreleased]

### Added

- GitHub Actions CI for unit tests and syntax checks
- Issue templates, PR template, contributing guide, security policy, and code of conduct
- Release note category config in `.github/release.yml`
- README screenshot and repository polish assets

## [0.1.0] - 2026-04-17

### Added

- Single-page Task Council workbench for `research` and `decision` workflows
- Stage-gated task progression with blockers, confidence, and iteration tracking
- Structured memory ledger with normalized memory kinds
- Artifact-driven outputs such as `final_report`, `decision_brief`, and `action_plan`
- Stage-aware model routing through `config.yaml`
- Hard-prompt benchmark runner and prompt pack
- Regression test suite for storage, workflow, API, session, and model config behavior

### Changed

- Shifted the product direction from moderated multi-agent chat toward task-oriented orchestration
- Strengthened task lifecycle handling and task-scoped active session management
- Improved repository readiness for open source use
