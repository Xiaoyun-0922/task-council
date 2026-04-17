import tempfile
import unittest
from pathlib import Path

from task_storage import TaskStorage


class TaskStorageTests(unittest.TestCase):
    def test_create_workspace_and_task_persists_expected_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            storage = TaskStorage(Path(tmp))
            workspace = storage.create_workspace("Biology", "research", ["amp"])
            task = storage.create_task(
                workspace_id=workspace.id,
                mode="research",
                title="Evaluate AMP workflow",
                goal="Judge feasibility",
                constraints=["local-first"],
                deliverable_type="final_report",
            )

            workspace_path = Path(tmp) / "workspaces" / workspace.id / "workspace.json"
            task_dir = Path(tmp) / "workspaces" / workspace.id / "tasks" / task.id

            self.assertTrue(workspace_path.exists())
            self.assertTrue((task_dir / "task.json").exists())
            self.assertTrue((task_dir / "memory.json").exists())
            self.assertTrue((task_dir / "artifacts.json").exists())
            self.assertTrue((task_dir / "transcript.json").exists())

    def test_list_and_load_saved_tasks(self):
        with tempfile.TemporaryDirectory() as tmp:
            storage = TaskStorage(Path(tmp))
            workspace = storage.create_workspace("Operations", "decision", [])
            created = storage.create_task(
                workspace_id=workspace.id,
                mode="decision",
                title="Choose launch plan",
                goal="Pick option",
                constraints=[],
                deliverable_type="decision_brief",
            )

            tasks = storage.list_tasks(workspace.id)
            loaded = storage.load_task(created.id, workspace.id)

            self.assertEqual(len(tasks), 1)
            self.assertEqual(tasks[0].id, created.id)
            self.assertEqual(loaded.id, created.id)


if __name__ == "__main__":
    unittest.main()
