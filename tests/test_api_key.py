import os
import tempfile
import unittest

from task_llm import load_api_defaults, require_api_key


class ApiKeyTests(unittest.TestCase):
    def tearDown(self):
        os.environ.pop("OPENAI_API_KEY", None)
        os.environ.pop("OPENAI_BASE_URL", None)
        os.environ.pop("OPENAI_MODEL", None)

    def test_require_api_key_reads_from_environment_when_config_missing(self):
        os.environ["OPENAI_API_KEY"] = "env-key"
        self.assertEqual(require_api_key(config_path="missing-config.yaml"), "env-key")

    def test_require_api_key_raises_when_missing(self):
        os.environ.pop("OPENAI_API_KEY", None)
        with self.assertRaises(RuntimeError):
            require_api_key(config_path="missing-config.yaml")

    def test_require_api_key_prefers_config_file_over_environment(self):
        os.environ["OPENAI_API_KEY"] = "env-key"
        with tempfile.TemporaryDirectory() as tmp:
            config_path = os.path.join(tmp, "config.yaml")
            with open(config_path, "w", encoding="utf-8") as handle:
                handle.write('api:\n  api_key: "config-key"\n')

            self.assertEqual(require_api_key(config_path=config_path), "config-key")

    def test_load_api_defaults_prefers_config_file_values(self):
        os.environ["OPENAI_BASE_URL"] = "https://env.example/v1"
        os.environ["OPENAI_MODEL"] = "env-model"
        with tempfile.TemporaryDirectory() as tmp:
            config_path = os.path.join(tmp, "config.yaml")
            with open(config_path, "w", encoding="utf-8") as handle:
                handle.write(
                    'api:\n'
                    '  base_url: "https://config.example/v1"\n'
                    '  default_model: "config-model"\n'
                    'advanced:\n'
                    '  temperature: 0.6\n'
                    '  max_tokens: 777\n'
                )

            defaults = load_api_defaults(config_path=config_path)

            self.assertEqual(defaults["base_url"], "https://config.example/v1")
            self.assertEqual(defaults["default_model"], "config-model")
            self.assertEqual(defaults["temperature"], 0.6)
            self.assertEqual(defaults["max_tokens"], 777)


if __name__ == "__main__":
    unittest.main()
