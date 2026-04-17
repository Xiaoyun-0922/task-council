from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from task_models import Artifact, MemoryEntry, Task, TranscriptEvent, Workspace


def utc_now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat()


class TaskStorage:
    def __init__(self, root: Path | str):
        self.root = Path(root)
        self.workspaces_root = self.root / "workspaces"
        self.workspaces_root.mkdir(parents=True, exist_ok=True)

    def create_workspace(self, name: str, mode_default: str, tags: list[str]) -> Workspace:
        timestamp = utc_now()
        workspace = Workspace(
            id=f"ws-{uuid.uuid4().hex[:8]}",
            name=name,
            mode_default=mode_default,
            created_at=timestamp,
            updated_at=timestamp,
            tags=list(tags),
        )
        workspace_dir = self.workspaces_root / workspace.id
        workspace_dir.mkdir(parents=True, exist_ok=True)
        (workspace_dir / "tasks").mkdir(exist_ok=True)
        self._write_json(workspace_dir / "workspace.json", workspace.to_dict())
        return workspace

    def list_workspaces(self) -> list[Workspace]:
        items: list[Workspace] = []
        for workspace_dir in sorted(self.workspaces_root.iterdir()) if self.workspaces_root.exists() else []:
            workspace_file = workspace_dir / "workspace.json"
            if workspace_file.exists():
                items.append(Workspace.from_dict(self._read_json(workspace_file)))
        return items

    def load_workspace(self, workspace_id: str) -> Workspace:
        return Workspace.from_dict(self._read_json(self._workspace_file(workspace_id)))

    def create_task(
        self,
        workspace_id: str,
        mode: str,
        title: str,
        goal: str,
        constraints: list[str],
        deliverable_type: str,
    ) -> Task:
        timestamp = utc_now()
        task = Task(
            id=f"task-{uuid.uuid4().hex[:8]}",
            workspace_id=workspace_id,
            mode=mode,
            title=title,
            goal=goal,
            constraints=list(constraints),
            deliverable_type=deliverable_type,
            status="draft",
            current_stage="intake",
            created_at=timestamp,
            updated_at=timestamp,
        )
        task_dir = self._task_dir(workspace_id, task.id)
        task_dir.mkdir(parents=True, exist_ok=True)
        self._write_json(task_dir / "task.json", task.to_dict())
        self._write_json(task_dir / "memory.json", [])
        self._write_json(task_dir / "artifacts.json", [])
        self._write_json(task_dir / "transcript.json", [])
        return task

    def list_tasks(self, workspace_id: str) -> list[Task]:
        tasks_root = self.workspaces_root / workspace_id / "tasks"
        if not tasks_root.exists():
            return []
        items: list[Task] = []
        for task_dir in sorted(tasks_root.iterdir()):
            task_file = task_dir / "task.json"
            if task_file.exists():
                items.append(Task.from_dict(self._read_json(task_file)))
        return items

    def load_task(self, task_id: str, workspace_id: str) -> Task:
        return Task.from_dict(self._read_json(self._task_dir(workspace_id, task_id) / "task.json"))

    def save_task(self, task: Task) -> Task:
        task.updated_at = utc_now()
        self._write_json(self._task_dir(task.workspace_id, task.id) / "task.json", task.to_dict())
        return task

    def load_memory(self, task_id: str, workspace_id: str) -> list[MemoryEntry]:
        return [
            MemoryEntry.from_dict(item)
            for item in self._read_json(self._task_dir(workspace_id, task_id) / "memory.json")
        ]

    def append_memory(self, task_id: str, workspace_id: str, entry: MemoryEntry) -> MemoryEntry:
        items = self._read_json(self._task_dir(workspace_id, task_id) / "memory.json")
        items.append(entry.to_dict())
        self._write_json(self._task_dir(workspace_id, task_id) / "memory.json", items)
        return entry

    def load_artifacts(self, task_id: str, workspace_id: str) -> list[Artifact]:
        return [
            Artifact.from_dict(item)
            for item in self._read_json(self._task_dir(workspace_id, task_id) / "artifacts.json")
        ]

    def append_artifact(self, task_id: str, workspace_id: str, artifact: Artifact) -> Artifact:
        items = self._read_json(self._task_dir(workspace_id, task_id) / "artifacts.json")
        items.append(artifact.to_dict())
        self._write_json(self._task_dir(workspace_id, task_id) / "artifacts.json", items)
        return artifact

    def load_transcript(self, task_id: str, workspace_id: str) -> list[TranscriptEvent]:
        return [
            TranscriptEvent.from_dict(item)
            for item in self._read_json(self._task_dir(workspace_id, task_id) / "transcript.json")
        ]

    def append_transcript(self, task_id: str, workspace_id: str, event: TranscriptEvent) -> TranscriptEvent:
        items = self._read_json(self._task_dir(workspace_id, task_id) / "transcript.json")
        items.append(event.to_dict())
        self._write_json(self._task_dir(workspace_id, task_id) / "transcript.json", items)
        return event

    def find_workspace_id_for_task(self, task_id: str) -> str:
        for workspace in self.list_workspaces():
            if (self._workspace_dir(workspace.id) / "tasks" / task_id / "task.json").exists():
                return workspace.id
        raise FileNotFoundError(f"Task not found: {task_id}")

    def _workspace_dir(self, workspace_id: str) -> Path:
        return self.workspaces_root / workspace_id

    def _workspace_file(self, workspace_id: str) -> Path:
        return self._workspace_dir(workspace_id) / "workspace.json"

    def _task_dir(self, workspace_id: str, task_id: str) -> Path:
        return self._workspace_dir(workspace_id) / "tasks" / task_id

    def _write_json(self, path: Path, payload: Any) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    def _read_json(self, path: Path) -> Any:
        return json.loads(path.read_text(encoding="utf-8"))
