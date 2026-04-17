import tempfile
import unittest
from pathlib import Path

from task_session import TaskSession
from task_storage import TaskStorage


class FakeLLMClient:
    def run_stage(self, *, mode, stage, task, working_memory, transcript):
        artifact = None
        if stage == "deliver":
            artifact = {
                "type": task.deliverable_type,
                "title": f"{task.title} output",
                "content": f"Deliverable for {task.title}",
            }
        return {
            "speaker": "Analyst",
            "message": f"Stage {stage} handled for {task.title}",
            "memory_entries": [
                {
                    "kind": "summary",
                    "content": f"{stage} summary",
                    "source": "model",
                    "confidence": "medium",
                    "speaker": "Analyst",
                    "supports": [],
                    "contradicts": [],
                }
            ],
            "artifact": artifact,
            "stage_control": {
                "advance": True,
                "confidence": "high",
                "completion_reason": f"{stage} complete",
                "blockers": [],
            },
        }


class TaskSessionTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.storage = TaskStorage(Path(self.temp_dir.name))
        self.workspace = self.storage.create_workspace("Research", "research", [])
        self.task = self.storage.create_task(
            workspace_id=self.workspace.id,
            mode="research",
            title="Assess architecture",
            goal="Validate design",
            constraints=[],
            deliverable_type="final_report",
        )
        self.session = TaskSession(storage=self.storage, llm_client=FakeLLMClient(), task_id=self.task.id)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_run_stage_appends_transcript_and_memory(self):
        result = self.session.run_current_stage()
        reloaded = self.storage.load_task(self.task.id, self.workspace.id)
        memory = self.storage.load_memory(self.task.id, self.workspace.id)
        transcript = self.storage.load_transcript(self.task.id, self.workspace.id)

        self.assertEqual(result["speaker"], "Research Lead")
        self.assertEqual(reloaded.current_stage, "clarify")
        self.assertEqual(reloaded.status, "in_progress")
        self.assertEqual(reloaded.stage_iteration, 1)
        self.assertEqual(reloaded.stage_confidence, "pending")
        self.assertEqual(len(memory), 1)
        self.assertEqual(memory[0].kind, "summary")
        self.assertEqual(len(transcript), 1)

    def test_run_until_complete_creates_deliverable_artifact(self):
        self.session.run_until_complete()

        reloaded = self.storage.load_task(self.task.id, self.workspace.id)
        artifacts = self.storage.load_artifacts(self.task.id, self.workspace.id)

        self.assertEqual(reloaded.status, "completed")
        self.assertTrue(artifacts)
        self.assertEqual(artifacts[-1].type, "final_report")

    def test_task_session_normalizes_memory_kinds_for_ui_categories(self):
        class KindHeavyClient:
            def run_stage(self, *, mode, stage, task, working_memory, transcript):
                return {
                    "speaker": "Analyst",
                    "message": "Mapped output",
                    "memory_entries": [
                        {
                            "kind": "hypothesis",
                            "content": "Hypothesis content",
                            "source": "model",
                            "confidence": "high",
                            "speaker": "Analyst",
                            "supports": [],
                            "contradicts": [],
                        },
                        {
                            "kind": "option",
                            "content": "Option content",
                            "source": "model",
                            "confidence": "medium",
                            "speaker": "Analyst",
                            "supports": [],
                            "contradicts": [],
                        },
                    ],
                    "artifact": None,
                    "stage_control": {
                        "advance": True,
                        "confidence": "medium",
                        "completion_reason": "Kinds captured",
                        "blockers": [],
                    },
                }

        session = TaskSession(storage=self.storage, llm_client=KindHeavyClient(), task_id=self.task.id)
        session.run_current_stage()
        memory = self.storage.load_memory(self.task.id, self.workspace.id)

        self.assertEqual(memory[0].kind, "claim")
        self.assertEqual(memory[0].raw_kind, "hypothesis")
        self.assertEqual(memory[1].kind, "decision")
        self.assertEqual(memory[1].raw_kind, "option")

    def test_task_session_tolerates_missing_kind_in_memory_entries(self):
        class LooseClient:
            def run_stage(self, *, mode, stage, task, working_memory, transcript):
                return {
                    "speaker": "Analyst",
                    "message": "Loose output",
                    "memory_entries": [
                        {
                            "content": "A memory entry without kind should not crash the session.",
                            "source": "model",
                            "confidence": "medium",
                            "speaker": "Analyst",
                        }
                    ],
                    "artifact": None,
                    "stage_control": {
                        "advance": True,
                        "confidence": "medium",
                        "completion_reason": "Loose entry accepted",
                        "blockers": [],
                    },
                }

        session = TaskSession(storage=self.storage, llm_client=LooseClient(), task_id=self.task.id)
        session.run_current_stage()
        memory = self.storage.load_memory(self.task.id, self.workspace.id)

        self.assertEqual(memory[0].kind, "summary")
        self.assertEqual(memory[0].raw_kind, "summary")

    def test_task_session_repeats_stage_when_gate_denies_advance(self):
        class GateClient:
            def run_stage(self, *, mode, stage, task, working_memory, transcript):
                return {
                    "speaker": "Analyst",
                    "message": "Need stronger evidence before moving on.",
                    "memory_entries": [
                        {
                            "kind": "question",
                            "content": "What experiment rules out confounding?",
                            "source": "model",
                            "confidence": "medium",
                            "speaker": "Analyst",
                            "supports": [],
                            "contradicts": [],
                        }
                    ],
                    "artifact": None,
                    "stage_control": {
                        "advance": False,
                        "confidence": "low",
                        "completion_reason": "Question is not yet discriminating enough.",
                        "blockers": ["Define the highest-value falsification test."],
                    },
                }

        session = TaskSession(storage=self.storage, llm_client=GateClient(), task_id=self.task.id)
        session.run_current_stage()
        reloaded = self.storage.load_task(self.task.id, self.workspace.id)

        self.assertEqual(reloaded.current_stage, "intake")
        self.assertEqual(reloaded.stage_iteration, 2)
        self.assertEqual(reloaded.stage_confidence, "low")
        self.assertEqual(reloaded.stage_blockers, ["Define the highest-value falsification test."])
        self.assertIn("discriminating", reloaded.stage_note)

    def test_task_session_normalizes_relation_fields_and_string_artifact(self):
        class LooseStructureClient:
            def run_stage(self, *, mode, stage, task, working_memory, transcript):
                return {
                    "speaker": "Analyst",
                    "message": "Deliverable emitted as a raw string.",
                    "memory_entries": [
                        {
                            "kind": "summary",
                            "content": "A concise summary",
                            "source": "model",
                            "confidence": "medium",
                            "speaker": "Analyst",
                            "supports": None,
                            "contradicts": "mem-1",
                        }
                    ],
                    "artifact": "Short deliverable body",
                    "stage_control": {
                        "advance": True,
                        "confidence": "high",
                        "completion_reason": "Ready to deliver",
                        "blockers": [],
                    },
                }

        task = self.storage.load_task(self.task.id, self.workspace.id)
        task.current_stage = "deliver"
        self.storage.save_task(task)

        session = TaskSession(storage=self.storage, llm_client=LooseStructureClient(), task_id=self.task.id)
        session.run_current_stage()
        memory = self.storage.load_memory(self.task.id, self.workspace.id)
        artifacts = self.storage.load_artifacts(self.task.id, self.workspace.id)

        self.assertEqual(memory[0].supports, [])
        self.assertEqual(memory[0].contradicts, ["mem-1"])
        self.assertEqual(artifacts[-1].type, "final_report")
        self.assertEqual(artifacts[-1].content, "Short deliverable body")


if __name__ == "__main__":
    unittest.main()
