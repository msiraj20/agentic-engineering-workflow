import tempfile
import unittest
from pathlib import Path

from agentic_engine.artifacts import create_run_directory, write_text


class ArtifactSafetyTests(unittest.TestCase):
    def test_run_ids_are_unique_and_existing_runs_are_not_overwritten(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            run, run_id = create_run_directory(temporary, "case-1")
            marker = run / "marker.txt"
            marker.write_text("keep", encoding="utf-8")
            self.assertEqual(run_id, "case-1")
            with self.assertRaisesRegex(FileExistsError, "will not be overwritten"):
                create_run_directory(temporary, "case-1")
            self.assertEqual(marker.read_text(encoding="utf-8"), "keep")

    def test_rejects_path_traversal_and_invalid_run_id(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            run, _ = create_run_directory(temporary)
            with self.assertRaisesRegex(ValueError, "Run ID"):
                create_run_directory(temporary, "..\\escape")
            with self.assertRaisesRegex(ValueError, "inside the run directory"):
                write_text(run, "..\\outside.txt", "nope")


if __name__ == "__main__":
    unittest.main()
