import importlib
import os
import tempfile
import unittest


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        os.environ["TASK_PLATFORM_DATA_DIR"] = self.temp_dir.name
        os.environ["OPENAI_API_KEY"] = "test-key"

        import server

        self.server = importlib.reload(server)
        self.client = self.server.app.test_client()

    def tearDown(self):
        self.temp_dir.cleanup()
        os.environ.pop("TASK_PLATFORM_DATA_DIR", None)
        os.environ.pop("OPENAI_API_KEY", None)

    def test_create_workspace_and_task_and_read_memory(self):
        workspace_resp = self.client.post(
            "/api/workspaces",
            json={"name": "Research Lab", "mode_default": "research", "tags": ["amp"]},
        )
        self.assertEqual(workspace_resp.status_code, 200)
        workspace = workspace_resp.get_json()

        task_resp = self.client.post(
            "/api/tasks",
            json={
                "workspace_id": workspace["id"],
                "mode": "research",
                "title": "Evaluate design",
                "goal": "Judge fit",
                "constraints": ["local-first"],
                "deliverable_type": "final_report",
            },
        )
        self.assertEqual(task_resp.status_code, 200)
        task = task_resp.get_json()

        memory_resp = self.client.get(f"/api/tasks/{task['id']}/memory")
        self.assertEqual(memory_resp.status_code, 200)
        self.assertEqual(memory_resp.get_json()["memory"], [])

    def test_modes_endpoint_exposes_research_and_decision(self):
        response = self.client.get("/api/modes")
        payload = response.get_json()

        self.assertEqual(response.status_code, 200)
        self.assertIn("research", payload["modes"])
        self.assertIn("decision", payload["modes"])

    def test_start_task_rejects_completed_tasks(self):
        workspace = self.client.post(
            "/api/workspaces",
            json={"name": "Decision Lab", "mode_default": "decision", "tags": []},
        ).get_json()
        task = self.client.post(
            "/api/tasks",
            json={
                "workspace_id": workspace["id"],
                "mode": "decision",
                "title": "Choose rollout",
                "goal": "Make a choice",
                "constraints": [],
                "deliverable_type": "decision_brief",
            },
        ).get_json()

        stored = self.server.storage.load_task(task["id"], workspace["id"])
        stored.status = "completed"
        self.server.storage.save_task(stored)

        response = self.client.post(f"/api/tasks/{task['id']}/start")

        self.assertEqual(response.status_code, 400)
        self.assertIn("already completed", response.get_json()["error"])

    def test_pause_task_requires_in_progress_status(self):
        workspace = self.client.post(
            "/api/workspaces",
            json={"name": "Research Lab", "mode_default": "research", "tags": []},
        ).get_json()
        task = self.client.post(
            "/api/tasks",
            json={
                "workspace_id": workspace["id"],
                "mode": "research",
                "title": "Inspect pathway",
                "goal": "Assess plausibility",
                "constraints": [],
                "deliverable_type": "final_report",
            },
        ).get_json()

        class FakeSession:
            def pause(self):
                return None

        self.server.active_sessions[task["id"]] = FakeSession()
        response = self.client.post(f"/api/tasks/{task['id']}/pause")

        self.assertEqual(response.status_code, 400)
        self.assertIn("Only in-progress tasks can be paused", response.get_json()["error"])


if __name__ == "__main__":
    unittest.main()
