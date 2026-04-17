from __future__ import annotations

import argparse
import json
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from task_llm import StageLLMClient, build_llm_client, load_api_defaults, require_api_key
from task_session import TaskSession
from task_storage import TaskStorage


DEFAULT_CASES_PATH = Path("docs/benchmarks/hard_prompt_benchmark_cases.json")
DEFAULT_OUTPUT_DIR = Path("docs/benchmarks/outputs")


def load_cases(path: Path) -> list[dict[str, Any]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    return list(payload.get("cases", []))


def select_cases(cases: list[dict[str, Any]], selected: list[str] | None) -> list[dict[str, Any]]:
    if not selected:
        return cases
    wanted = {item.strip().upper() for item in selected if item.strip()}
    return [case for case in cases if case["id"].upper() in wanted]


def build_runtime(config_path: str) -> tuple[StageLLMClient, dict[str, Any]]:
    defaults = load_api_defaults(config_path=config_path)
    client = build_llm_client(defaults["base_url"], require_api_key(config_path=config_path))
    return StageLLMClient(client, defaults), defaults


def run_case(case: dict[str, Any], passes: int, llm_runtime: StageLLMClient) -> dict[str, Any]:
    with tempfile.TemporaryDirectory() as temp_dir:
        storage = TaskStorage(Path(temp_dir))
        workspace = storage.create_workspace(name=f"Benchmark {case['mode']}", mode_default=case["mode"], tags=["benchmark"])
        task = storage.create_task(
            workspace_id=workspace.id,
            mode=case["mode"],
            title=case["title"],
            goal=case["goal"],
            constraints=case.get("constraints", []),
            deliverable_type=case["deliverable_type"],
        )
        session = TaskSession(storage=storage, llm_client=llm_runtime, task_id=task.id)

        stage_runs: list[dict[str, Any]] = []
        for _ in range(passes):
            before = storage.load_task(task.id, workspace.id)
            result = session.run_current_stage()
            after = storage.load_task(task.id, workspace.id)
            stage_runs.append(
                {
                    "from_stage": before.current_stage,
                    "to_stage": after.current_stage,
                    "status": after.status,
                    "stage_iteration": after.stage_iteration,
                    "stage_confidence": after.stage_confidence,
                    "stage_note": after.stage_note,
                    "stage_blockers": list(after.stage_blockers),
                    "speaker": result["speaker"],
                    "message": result["message"],
                    "memory_count": len(storage.load_memory(task.id, workspace.id)),
                    "artifact_count": len(storage.load_artifacts(task.id, workspace.id)),
                }
            )
            if after.status == "completed":
                break

        final_task = storage.load_task(task.id, workspace.id)
        memory = storage.load_memory(task.id, workspace.id)
        artifacts = storage.load_artifacts(task.id, workspace.id)
        transcript = storage.load_transcript(task.id, workspace.id)
        latest_artifact = artifacts[-1].to_dict() if artifacts else None

        return {
            "id": case["id"],
            "mode": case["mode"],
            "title": case["title"],
            "passes_run": len(stage_runs),
            "final_task": final_task.to_dict(),
            "latest_artifact": latest_artifact,
            "transcript_count": len(transcript),
            "memory_count": len(memory),
            "memory_kinds": sorted({entry.kind for entry in memory}),
            "stage_runs": stage_runs,
        }


def render_markdown(results: list[dict[str, Any]], defaults: dict[str, Any], config_path: str, cases_path: Path) -> str:
    lines = [
        "# Benchmark Run",
        "",
        f"- Timestamp: {datetime.now(UTC).replace(microsecond=0).isoformat()}",
        f"- Config: `{config_path}`",
        f"- Prompt pack: `{cases_path.as_posix()}`",
        f"- Base URL: `{defaults['base_url']}`",
        f"- Default model: `{defaults['default_model']}`",
        "",
    ]
    for result in results:
        final_task = result["final_task"]
        lines.extend(
            [
                f"## {result['id']} - {result['title']}",
                "",
                f"- Mode: `{result['mode']}`",
                f"- Final stage: `{final_task['current_stage']}`",
                f"- Final status: `{final_task['status']}`",
                f"- Stage confidence: `{final_task['stage_confidence']}`",
                f"- Memory count: `{result['memory_count']}`",
                f"- Memory kinds: `{', '.join(result['memory_kinds']) or 'none'}`",
                f"- Last note: {final_task['stage_note'] or '(none)' }",
            ]
        )
        if final_task.get("stage_blockers"):
            lines.append(f"- Blockers: {', '.join(final_task['stage_blockers'])}")
        if result["latest_artifact"]:
            lines.append(
                f"- Artifact: `{result['latest_artifact']['type']}` / {result['latest_artifact']['title']}"
            )
        lines.append("")
        lines.append("### Stage Runs")
        lines.append("")
        for run in result["stage_runs"]:
            lines.append(
                f"- `{run['from_stage']}` -> `{run['to_stage']}` | status=`{run['status']}` | "
                f"confidence=`{run['stage_confidence']}` | pass=`{run['stage_iteration']}`"
            )
            lines.append(f"- Gate note: {run['stage_note'] or '(none)'}")
            if run["stage_blockers"]:
                lines.append(f"- Gate blockers: {', '.join(run['stage_blockers'])}")
        lines.append("")
    return "\n".join(lines)


def write_outputs(results: list[dict[str, Any]], defaults: dict[str, Any], config_path: str, cases_path: Path, label: str) -> tuple[Path, Path]:
    DEFAULT_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    stem = f"{timestamp}-{label}" if label else timestamp
    json_path = DEFAULT_OUTPUT_DIR / f"{stem}.json"
    md_path = DEFAULT_OUTPUT_DIR / f"{stem}.md"

    summary = {
        "generated_at": datetime.now(UTC).replace(microsecond=0).isoformat(),
        "config_path": config_path,
        "cases_path": cases_path.as_posix(),
        "defaults": defaults,
        "results": results,
    }
    json_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    md_path.write_text(render_markdown(results, defaults, config_path, cases_path), encoding="utf-8")
    return json_path, md_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run hard-prompt benchmark cases through the task platform.")
    parser.add_argument("--config", default="config.yaml", help="Path to the config file.")
    parser.add_argument("--cases-path", default=str(DEFAULT_CASES_PATH), help="Path to the JSON prompt pack.")
    parser.add_argument("--cases", default="", help="Comma-separated case IDs, for example R1,D1. Empty means all.")
    parser.add_argument("--passes", type=int, default=2, help="How many stage passes to run for each case.")
    parser.add_argument("--label", default="benchmark", help="Suffix for the output file names.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    case_ids = [item for item in args.cases.split(",") if item.strip()]
    cases_path = Path(args.cases_path)
    cases = select_cases(load_cases(cases_path), case_ids)
    llm_runtime, defaults = build_runtime(args.config)
    results = [run_case(case, args.passes, llm_runtime) for case in cases]
    json_path, md_path = write_outputs(results, defaults, args.config, cases_path, args.label)
    print(json.dumps({"json": json_path.as_posix(), "markdown": md_path.as_posix(), "cases": len(results)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
