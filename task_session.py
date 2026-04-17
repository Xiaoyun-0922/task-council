from __future__ import annotations

import time
import uuid
from datetime import UTC, datetime
from typing import Callable

from task_models import Artifact, MemoryEntry, TranscriptEvent
from task_workflows import get_mode_definition, get_stage_definition, next_stage_name


class TaskSession:
    def __init__(self, storage, llm_client, task_id: str):
        self.storage = storage
        self.llm_client = llm_client
        self.task_id = task_id
        self.workspace_id = storage.find_workspace_id_for_task(task_id)
        self.is_running = False
        self.is_paused = False
        self.is_stopped = False
        self.on_stage_start: Callable | None = None
        self.on_stage_result: Callable | None = None
        self.on_status: Callable | None = None

    def pause(self):
        self.is_paused = True

    def resume(self):
        self.is_paused = False

    def stop(self):
        self.is_stopped = True
        self.is_running = False

    def run_until_complete(self):
        self.is_running = True
        while not self.is_stopped:
            task = self.storage.load_task(self.task_id, self.workspace_id)
            if task.status == "completed":
                self.is_running = False
                break
            while self.is_paused and not self.is_stopped:
                time.sleep(0.1)
            if self.is_stopped:
                break
            self.run_current_stage()
        self.is_running = False

    def run_current_stage(self) -> dict:
        task = self.storage.load_task(self.task_id, self.workspace_id)
        memory = self.storage.load_memory(self.task_id, self.workspace_id)
        artifacts = self.storage.load_artifacts(self.task_id, self.workspace_id)
        transcript = self.storage.load_transcript(self.task_id, self.workspace_id)
        task.status = "in_progress"
        self.storage.save_task(task)

        if self.on_stage_start:
            self.on_stage_start(task, task.current_stage)

        working_memory = self._build_working_memory(task, memory, artifacts)
        result = self.llm_client.run_stage(
            mode=task.mode,
            stage=task.current_stage,
            task=task,
            working_memory=working_memory,
            transcript=transcript,
        )
        stage_control = self._normalize_stage_control(result.get("stage_control"))
        result["speaker"] = get_stage_definition(task.mode, task.current_stage)["speaker"]

        event = TranscriptEvent(
            id=f"evt-{uuid.uuid4().hex[:8]}",
            task_id=task.id,
            round=len(transcript) + 1,
            speaker=result["speaker"],
            message=result["message"],
            type="message",
            timestamp=self._timestamp(),
        )
        self.storage.append_transcript(task.id, self.workspace_id, event)

        appended_entries: list[MemoryEntry] = []
        for item in result.get("memory_entries", []):
            normalized = self._normalize_memory_entry(item, result["speaker"], task.current_stage)
            if not normalized:
                continue
            entry = MemoryEntry(
                id=f"mem-{uuid.uuid4().hex[:8]}",
                task_id=task.id,
                kind=normalized["kind"],
                content=normalized["content"],
                source=normalized["source"],
                confidence=normalized["confidence"],
                speaker=normalized["speaker"],
                stage=task.current_stage,
                supports=normalized["supports"],
                contradicts=normalized["contradicts"],
                created_at=self._timestamp(),
                raw_kind=normalized["raw_kind"],
            )
            self.storage.append_memory(task.id, self.workspace_id, entry)
            appended_entries.append(entry)

        appended_artifact = None
        artifact_payload = self._normalize_artifact_payload(result.get("artifact"), task)
        if artifact_payload:
            appended_artifact = Artifact(
                id=f"art-{uuid.uuid4().hex[:8]}",
                task_id=task.id,
                type=artifact_payload["type"],
                title=artifact_payload["title"],
                content=artifact_payload["content"],
                created_at=self._timestamp(),
            )
            self.storage.append_artifact(task.id, self.workspace_id, appended_artifact)

        if stage_control["advance"]:
            next_stage = next_stage_name(task.mode, task.current_stage)
            if next_stage is None:
                task.status = "completed"
                task.stage_confidence = stage_control["confidence"]
                task.stage_blockers = []
                task.stage_note = stage_control["completion_reason"] or "Workflow completed."
            else:
                task.current_stage = next_stage
                task.status = "in_progress"
                task.stage_iteration = 1
                task.stage_confidence = "pending"
                task.stage_blockers = []
                task.stage_note = f"Stage advanced: {stage_control['completion_reason'] or 'ready for next stage'}"
        else:
            task.status = "in_progress"
            task.stage_iteration += 1
            task.stage_confidence = stage_control["confidence"]
            task.stage_blockers = stage_control["blockers"]
            task.stage_note = stage_control["completion_reason"] or "More evidence is needed before advancing."
        self.storage.save_task(task)

        if self.on_stage_result:
            self.on_stage_result(task, event, appended_entries, appended_artifact)
        if self.on_status:
            self.on_status(task)

        return result

    def _build_working_memory(self, task, memory_entries: list[MemoryEntry], artifacts: list[Artifact]) -> str:
        lines = [
            f"Task: {task.title}",
            f"Goal: {task.goal}",
            f"Current stage: {task.current_stage}",
        ]
        if task.constraints:
            lines.append("Constraints:")
            lines.extend(f"- {item}" for item in task.constraints)
        if getattr(task, "stage_note", ""):
            lines.append(f"Current stage note: {task.stage_note}")
        if getattr(task, "stage_blockers", []):
            lines.append("Current blockers:")
            lines.extend(f"- {item}" for item in task.stage_blockers)
        if artifacts:
            latest_artifact = artifacts[-1]
            lines.append(
                f"Latest artifact: [{latest_artifact.type}] {latest_artifact.title}: {latest_artifact.content}"
            )
        if memory_entries:
            lines.append("Structured memory ledger:")
            grouped: dict[str, list[MemoryEntry]] = {kind: [] for kind in get_mode_definition(task.mode)["memory_kinds"]}
            for entry in memory_entries[-14:]:
                grouped.setdefault(entry.kind, []).append(entry)
            for kind in get_mode_definition(task.mode)["memory_kinds"]:
                items = grouped.get(kind, [])
                if not items:
                    continue
                lines.append(f"{kind.capitalize()}:")
                for entry in items[-2:]:
                    lines.append(
                        f"- {entry.content} (speaker={entry.speaker}, stage={entry.stage}, confidence={entry.confidence})"
                    )
        return "\n".join(lines)

    def _timestamp(self) -> str:
        return datetime.now(UTC).replace(microsecond=0).isoformat()

    def _normalize_memory_entry(self, item: dict, default_speaker: str, stage: str) -> dict | None:
        if not isinstance(item, dict):
            return None

        content = str(item.get("content", "")).strip()
        if not content:
            return None

        raw_kind = str(item.get("kind") or "summary").strip() or "summary"
        return {
            "kind": self._normalize_memory_kind(raw_kind),
            "raw_kind": raw_kind,
            "content": content,
            "source": str(item.get("source") or "model"),
            "confidence": str(item.get("confidence") or "medium"),
            "speaker": str(item.get("speaker") or default_speaker),
            "supports": self._normalize_string_list(item.get("supports")),
            "contradicts": self._normalize_string_list(item.get("contradicts")),
            "stage": stage,
        }

    def _normalize_memory_kind(self, raw_kind: str) -> str:
        kind = raw_kind.lower().strip()

        if kind in {"claim", "hypothesis", "insight", "definition", "task_context", "goal", "constraint", "requirement", "research_question"}:
            return "claim"
        if kind in {"evidence", "evidence_target", "method"}:
            return "evidence"
        if kind in {"objection", "risk", "counterargument", "contradiction"}:
            return "objection"
        if kind in {"decision", "recommendation", "option"}:
            return "decision"
        if kind in {"todo", "action", "action_item", "next_step"}:
            return "todo"
        if kind in {"question", "open_question"}:
            return "question"
        return "summary"

    def _normalize_stage_control(self, payload: dict | None) -> dict:
        if not isinstance(payload, dict):
            payload = {}

        blockers = payload.get("blockers", [])
        if blockers is None:
            blockers = []
        if isinstance(blockers, str):
            blockers = [blockers]

        confidence = str(payload.get("confidence", "medium")).strip().lower() or "medium"
        if confidence not in {"low", "medium", "high", "pending"}:
            confidence = "medium"

        return {
            "advance": bool(payload.get("advance", False)),
            "confidence": confidence,
            "completion_reason": self._clean_optional_text(payload.get("completion_reason")),
            "blockers": [self._clean_optional_text(item) for item in blockers if self._clean_optional_text(item)][:3],
        }

    def _clean_optional_text(self, value) -> str:
        text = str(value or "").strip()
        if text.lower() in {"none", "null", "n/a"}:
            return ""
        return text

    def _normalize_string_list(self, value) -> list[str]:
        if value is None:
            return []
        if isinstance(value, str):
            cleaned = self._clean_optional_text(value)
            return [cleaned] if cleaned else []
        if isinstance(value, (list, tuple, set)):
            return [self._clean_optional_text(item) for item in value if self._clean_optional_text(item)]
        cleaned = self._clean_optional_text(value)
        return [cleaned] if cleaned else []

    def _normalize_artifact_payload(self, payload, task) -> dict | None:
        if payload is None:
            return None
        if isinstance(payload, str):
            content = self._clean_optional_text(payload)
            if not content:
                return None
            return {
                "type": task.deliverable_type,
                "title": f"{task.title} {task.current_stage}",
                "content": content,
            }
        if not isinstance(payload, dict):
            return None

        content = self._clean_optional_text(payload.get("content"))
        if not content:
            return None

        return {
            "type": self._clean_optional_text(payload.get("type")) or task.deliverable_type,
            "title": self._clean_optional_text(payload.get("title")) or f"{task.title} {task.current_stage}",
            "content": content,
        }
