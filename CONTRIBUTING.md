# Contributing

Thanks for contributing to Task Council.

## Development Setup

1. Install dependencies:

```bash
pip install -r requirements.txt
```

2. Create a local config:

```bash
cp config.example.yaml config.yaml
```

3. Add your own API key to `config.yaml`.

`config.yaml` is ignored by git. Do not commit real credentials.

## Run Locally

```bash
python server.py
```

Open `http://127.0.0.1:5000`.

## Tests

Run the regression suite before opening a pull request:

```bash
python -m unittest tests.test_task_models tests.test_task_storage tests.test_task_workflows tests.test_task_session tests.test_api tests.test_api_key tests.test_task_llm -v
python -m py_compile task_models.py task_storage.py task_workflows.py task_session.py task_llm.py server.py benchmark_runner.py
```

## Scope

Good contributions for this repo usually improve one of these areas:

- stage contracts and task progression
- structured memory and retrieval
- decision and research workflow quality
- benchmark coverage and evaluation
- one-page workbench UX

## Pull Requests

- Keep changes focused.
- Include tests or a reproducible verification step.
- Mention benchmark impact when prompt or workflow behavior changes.
- Avoid committing local data, benchmark outputs, or secrets.

## Security

- Never commit `config.yaml`.
- Do not include real API keys in issues, pull requests, or screenshots.
