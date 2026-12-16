import unittest

from agentic_engine.validation import validate_plan


class PlanValidationTests(unittest.TestCase):
    def test_valid_plan_and_open_question_are_reported(self) -> None:
        result = validate_plan(
            {"normalized": "Build an unspecified service", "open_questions": [{"id": "scope"}]},
            {
                "tasks": [
                    {"id": "design", "depends_on": []},
                    {"id": "build", "depends_on": ["design"]},
                ]
            },
        )
        self.assertEqual(result["status"], "passed_with_open_questions")
        self.assertFalse(result["failures"])

    def test_dependency_cycle_fails_plan_validation(self) -> None:
        result = validate_plan(
            {"normalized": "Build a service", "open_questions": []},
            {
                "tasks": [
                    {"id": "a", "depends_on": ["b"]},
                    {"id": "b", "depends_on": ["a"]},
                ]
            },
        )
        self.assertEqual(result["status"], "failed")
        self.assertIn("cycle", result["failures"][0])

    def test_non_string_dependency_fails_cleanly(self) -> None:
        result = validate_plan(
            {"normalized": "Build a service", "open_questions": []},
            {"tasks": [{"id": "a", "depends_on": [{"bad": "value"}]}]},
        )
        self.assertEqual(result["status"], "failed")


if __name__ == "__main__":
    unittest.main()
