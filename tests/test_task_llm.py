import json
import os
import tempfile
import unittest
from types import SimpleNamespace

from task_llm import StageLLMClient, load_api_defaults


class _FakeCompletions:
    def __init__(self):
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(
                        content=json.dumps(
                            {
                                "speaker": "Controller",
                                "message": "ok",
                                "memory_entries": [],
                                "artifact": None,
                            }
                        )
                    )
                )
            ]
        )


class _FakeClient:
    def __init__(self):
        self.chat = SimpleNamespace(completions=_FakeCompletions())


class _FakeTask:
    def __init__(self, mode: str):
        self.mode = mode
        self.title = "Task"
        self.goal = "Goal"
        self.constraints = []
        self.deliverable_type = "final_report"


class TaskLlmTests(unittest.TestCase):
    def tearDown(self):
        os.environ.pop("OPENAI_BASE_URL", None)
        os.environ.pop("OPENAI_MODEL", None)

    def test_load_api_defaults_includes_mode_models_from_config(self):
        with tempfile.TemporaryDirectory() as tmp:
            config_path = os.path.join(tmp, "config.yaml")
            with open(config_path, "w", encoding="utf-8") as handle:
                handle.write(
                    'api:\n'
                    '  base_url: "https://config.example/v1"\n'
                    '  default_model: "default-model"\n'
                    'modes:\n'
                    '  research:\n'
                    '    model: "research-model"\n'
                    '    stages:\n'
                    '      challenge:\n'
                    '        model: "research-red-team"\n'
                    '  decision:\n'
                    '    model: "decision-model"\n'
                )

            defaults = load_api_defaults(config_path=config_path)

            self.assertEqual(defaults["mode_models"]["research"], "research-model")
            self.assertEqual(defaults["mode_models"]["decision"], "decision-model")
            self.assertEqual(defaults["mode_stage_models"]["research"]["challenge"], "research-red-team")

    def test_stage_llm_client_uses_research_model_from_config(self):
        client = _FakeClient()
        llm = StageLLMClient(
            client,
            {
                "base_url": "https://config.example/v1",
                "default_model": "default-model",
                "mode_models": {"research": "research-model", "decision": "decision-model"},
                "mode_stage_models": {},
                "temperature": 0.3,
                "max_tokens": 100,
            },
        )

        llm.run_stage(
            mode="research",
            stage="clarify",
            task=_FakeTask("research"),
            working_memory="memory",
            transcript=[],
        )

        self.assertEqual(client.chat.completions.calls[-1]["model"], "research-model")

    def test_stage_llm_client_falls_back_to_default_model_when_mode_not_configured(self):
        client = _FakeClient()
        llm = StageLLMClient(
            client,
            {
                "base_url": "https://config.example/v1",
                "default_model": "default-model",
                "mode_models": {"research": "research-model"},
                "mode_stage_models": {},
                "temperature": 0.3,
                "max_tokens": 100,
            },
        )

        llm.run_stage(
            mode="decision",
            stage="recommend",
            task=_FakeTask("decision"),
            working_memory="memory",
            transcript=[],
        )

        self.assertEqual(client.chat.completions.calls[-1]["model"], "default-model")

    def test_stage_llm_client_parses_fenced_json_payload(self):
        client = _FakeClient()
        fenced_payload = {
            "speaker": "researcher",
            "message": "Structured memory should reduce drift.",
            "memory_entries": [
                {
                    "kind": "hypothesis",
                    "content": "Structured memory reduces drift.",
                    "source": "assistant",
                    "confidence": 0.8,
                    "speaker": "researcher",
                    "supports": [],
                    "contradicts": [],
                }
            ],
            "artifact": None,
        }
        client.chat.completions.create = lambda **kwargs: SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(content=f"```json\n{json.dumps(fenced_payload)}\n```")
                )
            ]
        )

        llm = StageLLMClient(
            client,
            {
                "base_url": "https://config.example/v1",
                "default_model": "default-model",
                "mode_models": {},
                "mode_stage_models": {},
                "temperature": 0.3,
                "max_tokens": 100,
            },
        )

        result = llm.run_stage(
            mode="research",
            stage="clarify",
            task=_FakeTask("research"),
            working_memory="memory",
            transcript=[],
        )

        self.assertEqual(result["speaker"], "Research Lead")
        self.assertEqual(result["memory_entries"][0]["kind"], "hypothesis")
        self.assertEqual(result["stage_control"]["advance"], False)

    def test_stage_llm_client_uses_stage_override_model_when_present(self):
        client = _FakeClient()
        llm = StageLLMClient(
            client,
            {
                "base_url": "https://config.example/v1",
                "default_model": "default-model",
                "mode_models": {"research": "research-model"},
                "mode_stage_models": {"research": {"challenge": "research-red-team"}},
                "temperature": 0.3,
                "max_tokens": 100,
            },
        )

        llm.run_stage(
            mode="research",
            stage="challenge",
            task=_FakeTask("research"),
            working_memory="memory",
            transcript=[],
        )

        self.assertEqual(client.chat.completions.calls[-1]["model"], "research-red-team")

    def test_stage_llm_client_system_prompt_enforces_compact_json_output(self):
        client = _FakeClient()
        llm = StageLLMClient(
            client,
            {
                "base_url": "https://config.example/v1",
                "default_model": "default-model",
                "mode_models": {},
                "mode_stage_models": {},
                "temperature": 0.3,
                "max_tokens": 100,
            },
        )

        prompt = llm._build_system_prompt("research", "challenge")

        self.assertIn("Return valid JSON only", prompt)
        self.assertIn("Do not wrap JSON in markdown fences", prompt)
        self.assertIn("Keep message under 120 words", prompt)
        self.assertIn("Return at most 4 memory entries", prompt)
        self.assertIn("stage_control", prompt)
        self.assertIn("Do not jump ahead into later-stage behavior", prompt)

    def test_stage_llm_client_normalizes_none_completion_reason(self):
        client = _FakeClient()
        llm = StageLLMClient(
            client,
            {
                "base_url": "https://config.example/v1",
                "default_model": "default-model",
                "mode_models": {},
                "mode_stage_models": {},
                "temperature": 0.3,
                "max_tokens": 100,
            },
        )

        normalized = llm._normalize_stage_control(
            {"advance": False, "confidence": "medium", "completion_reason": "None", "blockers": None}
        )

        self.assertEqual(normalized["completion_reason"], "")
        self.assertEqual(normalized["blockers"], [])

    def test_stage_llm_client_fallback_response_fails_closed(self):
        client = _FakeClient()
        client.chat.completions.create = lambda **kwargs: SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content="not json at all"))]
        )
        llm = StageLLMClient(
            client,
            {
                "base_url": "https://config.example/v1",
                "default_model": "default-model",
                "mode_models": {},
                "mode_stage_models": {},
                "temperature": 0.3,
                "max_tokens": 100,
            },
        )

        result = llm.run_stage(
            mode="research",
            stage="clarify",
            task=_FakeTask("research"),
            working_memory="memory",
            transcript=[],
        )

        self.assertFalse(result["stage_control"]["advance"])
        self.assertEqual(result["speaker"], "Research Lead")


if __name__ == "__main__":
    unittest.main()
