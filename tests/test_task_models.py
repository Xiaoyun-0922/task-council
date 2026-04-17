import unittest

from task_models import Artifact, MemoryEntry, Task, TranscriptEvent, Workspace


class TaskModelSerializationTests(unittest.TestCase):
    def test_workspace_round_trip_serialization(self):
        workspace = Workspace(
            id="ws-1",
            name="Local Research",
            mode_default="research",
            created_at="2026-04-16T10:00:00",
            updated_at="2026-04-16T10:00:00",
            tags=["biology"],
        )

        payload = workspace.to_dict()

        self.assertEqual(payload["id"], "ws-1")
        self.assertEqual(Workspace.from_dict(payload), workspace)

    def test_task_and_memory_entry_serialization(self):
        task = Task(
            id="task-1",
            workspace_id="ws-1",
            mode="research",
            title="Assess AMP workflow",
            goal="Decide whether the workflow is viable",
            constraints=["local-first"],
            deliverable_type="final_report",
            status="draft",
            current_stage="intake",
            created_at="2026-04-16T10:00:00",
            updated_at="2026-04-16T10:00:00",
            stage_iteration=2,
            stage_confidence="medium",
            stage_blockers=["Need a cleaner causal test"],
            stage_note="More evidence is needed before advancing.",
        )
        entry = MemoryEntry(
            id="mem-1",
            task_id="task-1",
            kind="claim",
            content="Sequence alone is not sufficient.",
            source="user",
            confidence="medium",
            speaker="Analyst",
            stage="collect_evidence",
            supports=[],
            contradicts=[],
            created_at="2026-04-16T10:05:00",
        )
        artifact = Artifact(
            id="art-1",
            task_id="task-1",
            type="final_report",
            title="AMP report",
            content="Report body",
            created_at="2026-04-16T10:06:00",
        )
        event = TranscriptEvent(
            id="evt-1",
            task_id="task-1",
            round=1,
            speaker="Analyst",
            message="We should inspect structure.",
            type="message",
            timestamp="2026-04-16T10:07:00",
        )

        self.assertEqual(Task.from_dict(task.to_dict()), task)
        self.assertEqual(MemoryEntry.from_dict(entry.to_dict()), entry)
        self.assertEqual(Artifact.from_dict(artifact.to_dict()), artifact)
        self.assertEqual(TranscriptEvent.from_dict(event.to_dict()), event)

    def test_task_from_dict_backfills_new_stage_fields_for_older_payloads(self):
        payload = {
            "id": "task-legacy",
            "workspace_id": "ws-1",
            "mode": "research",
            "title": "Legacy task",
            "goal": "Keep old payloads loading",
            "constraints": [],
            "deliverable_type": "final_report",
            "status": "draft",
            "current_stage": "intake",
            "created_at": "2026-04-16T10:00:00",
            "updated_at": "2026-04-16T10:00:00",
        }

        task = Task.from_dict(payload)

        self.assertEqual(task.stage_iteration, 1)
        self.assertEqual(task.stage_confidence, "pending")
        self.assertEqual(task.stage_blockers, [])
        self.assertEqual(task.stage_note, "")


if __name__ == "__main__":
    unittest.main()
