from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(eq=True)
class Workspace:
    id: str
    name: str
    mode_default: str
    created_at: str
    updated_at: str
    tags: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "mode_default": self.mode_default,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "tags": list(self.tags),
        }

    @classmethod
    def from_dict(cls, payload: dict) -> "Workspace":
        return cls(
            id=payload["id"],
            name=payload["name"],
            mode_default=payload["mode_default"],
            created_at=payload["created_at"],
            updated_at=payload["updated_at"],
            tags=list(payload.get("tags", [])),
        )


@dataclass(eq=True)
class Task:
    id: str
    workspace_id: str
    mode: str
    title: str
    goal: str
    constraints: list[str]
    deliverable_type: str
    status: str
    current_stage: str
    created_at: str
    updated_at: str
    stage_iteration: int = 1
    stage_confidence: str = "pending"
    stage_blockers: list[str] = field(default_factory=list)
    stage_note: str = ""

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "workspace_id": self.workspace_id,
            "mode": self.mode,
            "title": self.title,
            "goal": self.goal,
            "constraints": list(self.constraints),
            "deliverable_type": self.deliverable_type,
            "status": self.status,
            "current_stage": self.current_stage,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "stage_iteration": self.stage_iteration,
            "stage_confidence": self.stage_confidence,
            "stage_blockers": list(self.stage_blockers),
            "stage_note": self.stage_note,
        }

    @classmethod
    def from_dict(cls, payload: dict) -> "Task":
        return cls(
            id=payload["id"],
            workspace_id=payload["workspace_id"],
            mode=payload["mode"],
            title=payload["title"],
            goal=payload["goal"],
            constraints=list(payload.get("constraints", [])),
            deliverable_type=payload["deliverable_type"],
            status=payload["status"],
            current_stage=payload["current_stage"],
            created_at=payload["created_at"],
            updated_at=payload["updated_at"],
            stage_iteration=int(payload.get("stage_iteration", 1)),
            stage_confidence=payload.get("stage_confidence", "pending"),
            stage_blockers=list(payload.get("stage_blockers", [])),
            stage_note=payload.get("stage_note", ""),
        )


@dataclass(eq=True)
class MemoryEntry:
    id: str
    task_id: str
    kind: str
    content: str
    source: str
    confidence: str
    speaker: str
    stage: str
    supports: list[str]
    contradicts: list[str]
    created_at: str
    raw_kind: str = ""

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "task_id": self.task_id,
            "kind": self.kind,
            "content": self.content,
            "source": self.source,
            "confidence": self.confidence,
            "speaker": self.speaker,
            "stage": self.stage,
            "supports": list(self.supports),
            "contradicts": list(self.contradicts),
            "created_at": self.created_at,
            "raw_kind": self.raw_kind,
        }

    @classmethod
    def from_dict(cls, payload: dict) -> "MemoryEntry":
        return cls(
            id=payload["id"],
            task_id=payload["task_id"],
            kind=payload["kind"],
            content=payload["content"],
            source=payload["source"],
            confidence=payload["confidence"],
            speaker=payload["speaker"],
            stage=payload["stage"],
            supports=list(payload.get("supports", [])),
            contradicts=list(payload.get("contradicts", [])),
            created_at=payload["created_at"],
            raw_kind=payload.get("raw_kind", ""),
        )


@dataclass(eq=True)
class Artifact:
    id: str
    task_id: str
    type: str
    title: str
    content: str
    created_at: str

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "task_id": self.task_id,
            "type": self.type,
            "title": self.title,
            "content": self.content,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, payload: dict) -> "Artifact":
        return cls(
            id=payload["id"],
            task_id=payload["task_id"],
            type=payload["type"],
            title=payload["title"],
            content=payload["content"],
            created_at=payload["created_at"],
        )


@dataclass(eq=True)
class TranscriptEvent:
    id: str
    task_id: str
    round: int
    speaker: str
    message: str
    type: str
    timestamp: str

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "task_id": self.task_id,
            "round": self.round,
            "speaker": self.speaker,
            "message": self.message,
            "type": self.type,
            "timestamp": self.timestamp,
        }

    @classmethod
    def from_dict(cls, payload: dict) -> "TranscriptEvent":
        return cls(
            id=payload["id"],
            task_id=payload["task_id"],
            round=payload["round"],
            speaker=payload["speaker"],
            message=payload["message"],
            type=payload["type"],
            timestamp=payload["timestamp"],
        )
