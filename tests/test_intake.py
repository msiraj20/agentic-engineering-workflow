import unittest

from agentic_engine.intake import RequirementAnalyzer


class RequirementAnalyzerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.analyzer = RequirementAnalyzer()

    def test_normalizes_and_classifies_url_shortener(self) -> None:
        result = self.analyzer.analyze(
            "  Build   a scalable URL shortener with APIs, persistence, and analytics. "
        )
        self.assertEqual(result["category"], "greenfield")
        self.assertIn("api", result["capabilities"])
        self.assertEqual(result["open_questions"], [])
        self.assertTrue(result["assumptions"])

    def test_marks_stock_domain_ambiguous(self) -> None:
        result = self.analyzer.analyze("Build a stock recommender.")
        self.assertEqual(result["open_questions"][0]["id"], "stock_domain")

    def test_pension_needs_domain_rules(self) -> None:
        result = self.analyzer.analyze("Calculate employee pension by salary and service years.")
        self.assertIn("pension_rules", [item["id"] for item in result["open_questions"]])

    def test_inventory_alerts_need_threshold_and_source_policy(self) -> None:
        result = self.analyzer.analyze(
            "Build an inventory service to alert on stock over and under levels with analytics."
        )
        self.assertIn("inventory_policy", [item["id"] for item in result["open_questions"]])

    def test_clarification_resolves_known_question(self) -> None:
        result = self.analyzer.analyze(
            "Build a stock recommender.",
            {"stock_domain": "publicly traded equities"},
        )
        self.assertEqual(result["open_questions"], [])
        self.assertTrue(any("publicly traded equities" in item for item in result["assumptions"]))

    def test_rejects_empty_requirement(self) -> None:
        with self.assertRaises(ValueError):
            self.analyzer.analyze("   ")


if __name__ == "__main__":
    unittest.main()
