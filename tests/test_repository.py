import tempfile
import unittest
from pathlib import Path

from agentic_engine.repository import RepositoryAnalyzer


class RepositoryAnalyzerTests(unittest.TestCase):
    def test_scans_structure_read_only_and_ignores_secret_files(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "pyproject.toml").write_text("[project]\n", encoding="utf-8")
            (root / "url_service.py").write_text("def redirect(): pass\n", encoding="utf-8")
            (root / ".env").write_text("TOKEN=do-not-read", encoding="utf-8")
            (root / ".git").mkdir()
            (root / ".git" / "secret.py").write_text("ignored", encoding="utf-8")
            result = RepositoryAnalyzer().analyze(str(root), "url service redirect")
            self.assertTrue(result["read_only"])
            self.assertIn("pyproject.toml", result["manifests"])
            self.assertIn("url_service.py", result["relevant_files"])
            self.assertNotIn(".env", result["manifests"])
            self.assertEqual(len(list(root.iterdir())), 4)

    def test_missing_repository_path_is_reported(self) -> None:
        with self.assertRaises(FileNotFoundError):
            RepositoryAnalyzer().analyze(r"C:\path\that\does\not\exist", "feature")

    def test_greenfield_has_explicit_context(self) -> None:
        result = RepositoryAnalyzer().analyze(None, "Create a service")
        self.assertFalse(result["provided"])
        self.assertIn("greenfield", result["architecture_signals"][0].casefold())


if __name__ == "__main__":
    unittest.main()
