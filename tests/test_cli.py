import json
import tempfile
import unittest
from pathlib import Path

from agentic_engine.cli import main


class CliIntegrationTests(unittest.TestCase):
    def test_url_shortener_run_generates_and_validates_service(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "runs"
            code = main(
                [
                    "--requirement",
                    "Build a scalable URL shortener service with APIs, persistence, and analytics.",
                    "--output",
                    str(output),
                    "--run-id",
                    "shortener-demo",
                    "--approve-plan",
                ]
            )
            run = output / "shortener-demo"
            self.assertEqual(code, 0)
            self.assertTrue((run / "generated/url_shortener/app.py").is_file())
            self.assertTrue((run / "design/openapi.yaml").is_file())
            self.assertTrue((run / "validation/test-output.txt").is_file())
            state = json.loads((run / "orchestration/final-state.json").read_text(encoding="utf-8"))
            self.assertEqual(state["status"], "passed")
            self.assertFalse(state["source_repository_modified"])

    def test_ambiguous_requirement_stops_before_generation(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "runs"
            code = main(
                [
                    "--requirement",
                    "Build a stock recommender",
                    "--output",
                    str(output),
                    "--run-id",
                    "ambiguous",
                    "--approve-plan",
                ]
            )
            run = output / "ambiguous"
            self.assertEqual(code, 0)
            self.assertTrue((run / "engineering-summary.md").is_file())
            self.assertFalse((run / "generated").exists())
            state = json.loads((run / "orchestration/final-state.json").read_text(encoding="utf-8"))
            self.assertEqual(state["status"], "awaiting_clarification")

    def test_clarified_stock_request_generates_review_scaffold(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "runs"
            answers = Path(temporary) / "answers.json"
            answers.write_text(
                json.dumps({"stock_domain": "publicly traded equities"}),
                encoding="utf-8",
            )
            code = main(
                [
                    "--requirement",
                    "Build a stock recommender",
                    "--answers-file",
                    str(answers),
                    "--output",
                    str(output),
                    "--run-id",
                    "stock-plan",
                    "--approve-plan",
                ]
            )
            run = output / "stock-plan"
            self.assertEqual(code, 0)
            self.assertTrue((run / "generated/implementation-not-generated.txt").is_file())
            state = json.loads((run / "orchestration/final-state.json").read_text(encoding="utf-8"))
            self.assertEqual(state["status"], "passed_with_limits")

    def test_plan_requires_explicit_approval_for_generation(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "runs"
            code = main(
                [
                    "--requirement",
                    "Build a service to manage projects.",
                    "--output",
                    str(output),
                    "--run-id",
                    "plan-only",
                ]
            )
            run = output / "plan-only"
            self.assertEqual(code, 0)
            self.assertFalse((run / "generated").exists())
            self.assertEqual(
                json.loads((run / "orchestration/final-state.json").read_text(encoding="utf-8"))["status"],
                "awaiting_approval",
            )

    def test_run_id_collision_does_not_overwrite_prior_output(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "runs"
            args = [
                "--requirement", "Build a service.",
                "--output", str(output),
                "--run-id", "same-run",
            ]
            self.assertEqual(main(args), 0)
            marker = output / "same-run" / "marker"
            marker.write_text("preserve", encoding="utf-8")
            self.assertEqual(main(args), 2)
            self.assertEqual(marker.read_text(encoding="utf-8"), "preserve")


if __name__ == "__main__":
    unittest.main()
