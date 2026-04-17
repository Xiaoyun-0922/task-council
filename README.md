# Task Council

[![CI](https://github.com/Xiaoyun-0922/task-council/actions/workflows/ci.yml/badge.svg)](https://github.com/Xiaoyun-0922/task-council/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/tag/Xiaoyun-0922/task-council)](https://github.com/Xiaoyun-0922/task-council/releases)
[![License](https://img.shields.io/github/license/Xiaoyun-0922/task-council)](LICENSE)

Task Council is a local-first AI workbench that turns drifting chats into structured research and decision workflows with memory, stage gates, and deliverables.

It runs as a Flask app with a single-page workbench UI, file-backed task storage, stage-based orchestration, and benchmark tooling for hard prompts.

![Task Council workbench](docs/assets/task-council-workbench.png)

## Highlights

- One-page workbench for research and decision workflows
- Structured memory ledger instead of raw transcript-only context
- Stage-gated task progression with blockers, confidence, and iteration tracking
- Artifact-first outputs such as decision briefs and final reports
- Benchmark harness for hard prompts and prompt/model A/B testing

## What It Does

- Runs two guided workflows: `research` and `decision`
- Stores reusable structured memory instead of relying on raw chat history alone
- Advances work through explicit stages such as `clarify`, `collect_evidence`, `challenge`, `recommend`, and `plan`
- Exposes stage confidence, blockers, and iteration count in the UI
- Produces artifacts such as `final_report`, `decision_brief`, and `action_plan`
- Supports stage-aware model routing from `config.yaml`
- Includes a benchmark runner for evaluating prompt and model changes on difficult tasks

## Why This Exists

Most chat interfaces are good at talking and bad at converging. This project is built around a different assumption:

- transcript is secondary
- memory is structured
- stages are explicit
- outputs should be reusable

The result is closer to a task reasoning workbench than a chat app.

## Stack

- Python
- Flask
- Flask-SocketIO
- OpenAI-compatible API client
- Plain HTML/CSS/JavaScript frontend
- File-backed local storage
- `unittest` for regression coverage

## Quick Start

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure models

Copy the example config and set your own API key:

```bash
cp config.example.yaml config.yaml
```

`config.yaml` is gitignored on purpose. Do not commit real keys.

### 3. Run the app

```bash
python server.py
```

Open `http://127.0.0.1:5000`.

## Configuration

Model routing is defined in `config.yaml`.

- `api.default_model`: fallback model
- `modes.research.model`: default research model
- `modes.decision.model`: default decision model
- `modes.<mode>.stages.<stage>.model`: override only one stage

Example:

```yaml
modes:
  research:
    model: "Qwen3-235B-A22B-Thinking-2507"
    stages:
      challenge:
        model: "DeepSeek-V3.2-Thinking"
  decision:
    model: "Qwen3-235B-A22B-Instruct-2507"
    stages:
      recommend:
        model: "DeepSeek-V3.2-Instruct"
```

## Benchmarks

The repo includes a hard-prompt benchmark pack and a runner:

```bash
python benchmark_runner.py --config config.yaml --cases R1,D1 --passes 6 --label local-run
```

Core benchmark assets:

- [`docs/benchmarks/hard_prompt_benchmark_cases.json`](docs/benchmarks/hard_prompt_benchmark_cases.json)
- [`docs/benchmarks/2026-04-16-hard-prompt-benchmark.md`](docs/benchmarks/2026-04-16-hard-prompt-benchmark.md)
- [`docs/benchmarks/2026-04-16-hard-prompt-benchmark-prompts.md`](docs/benchmarks/2026-04-16-hard-prompt-benchmark-prompts.md)

Generated benchmark outputs are ignored by git.

## Releases

This repository now includes:

- [`CHANGELOG.md`](CHANGELOG.md) for human-readable release history
- [`.github/release.yml`](.github/release.yml) for GitHub auto-generated release note categories
- [`docs/releases/v0.1.0.md`](docs/releases/v0.1.0.md) as the prepared release note body for the first public version

For the first public tag, `0.1.0` is the current baseline.

## Roadmap

The current direction and next milestones are tracked in [ROADMAP.md](ROADMAP.md).

## Project Layout

```text
templates/index.html      # single-page workbench UI
server.py                 # Flask app and task API
task_models.py            # dataclasses for tasks, memory, artifacts, transcript
task_storage.py           # file-backed workspace and task persistence
task_workflows.py         # mode definitions and stage contracts
task_session.py           # runtime stage execution and memory/artifact persistence
task_llm.py               # config loading and OpenAI-compatible stage client
benchmark_runner.py       # repeatable benchmark harness
tests/                    # regression tests
```

## Verification

The current release was verified with:

```bash
python -m unittest tests.test_task_models tests.test_task_storage tests.test_task_workflows tests.test_task_session tests.test_api tests.test_api_key tests.test_task_llm -v
python -m py_compile task_models.py task_storage.py task_workflows.py task_session.py task_llm.py server.py benchmark_runner.py
```

## Notes

- `config.yaml`, `data/`, `tmp/`, local benchmark outputs, and local assistant metadata are ignored by git.
- `discussion_engine.py` and `multi_ai_discussion.py` are retained as earlier prototypes and reference points.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for setup, testing, and pull request expectations.

## GitHub Metadata

Suggested `About`, `Topics`, and release title text are collected in [`docs/github-metadata.md`](docs/github-metadata.md).

## License

MIT
