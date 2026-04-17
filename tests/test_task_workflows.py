import unittest

from task_workflows import first_stage_name, get_mode_definition, get_stage_definition, next_stage_name


class TaskWorkflowTests(unittest.TestCase):
    def test_research_mode_stages_are_ordered(self):
        definition = get_mode_definition("research")
        self.assertEqual(
            definition["stages"],
            [
                "intake",
                "clarify",
                "decompose",
                "collect_evidence",
                "challenge",
                "synthesize",
                "deliver",
            ],
        )

    def test_next_stage_name_returns_none_after_last_stage(self):
        self.assertEqual(first_stage_name("decision"), "intake")
        self.assertEqual(next_stage_name("decision", "recommend"), "plan")
        self.assertIsNone(next_stage_name("decision", "plan"))

    def test_stage_definition_exposes_prompt_contract_metadata(self):
        definition = get_stage_definition("research", "challenge")

        self.assertEqual(definition["speaker"], "Red Team")
        self.assertIn("objection", definition["memory_focus"])
        self.assertTrue(definition["advance_when"])


if __name__ == "__main__":
    unittest.main()
