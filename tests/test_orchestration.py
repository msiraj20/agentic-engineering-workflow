import threading
import unittest

from agentic_engine.models import RetryableTaskError, TaskDefinition, TaskState
from agentic_engine.orchestration import WorkflowExecutor


class WorkflowExecutorTests(unittest.TestCase):
    def test_independent_tasks_join_at_dependent_task(self) -> None:
        tasks = [
            TaskDefinition("left", (), lambda _: {"value": 2}),
            TaskDefinition("right", (), lambda _: {"value": 3}),
            TaskDefinition(
                "join",
                ("left", "right"),
                lambda context: {
                    "total": context["left"]["value"] + context["right"]["value"]
                },
            ),
        ]
        result = WorkflowExecutor(max_workers=2).run(tasks)
        self.assertTrue(result.succeeded)
        self.assertEqual(result.outputs["join"]["total"], 5)

    def test_retries_only_explicitly_retryable_failures(self) -> None:
        attempts = 0
        lock = threading.Lock()

        def sometimes_fails(_):
            nonlocal attempts
            with lock:
                attempts += 1
                current = attempts
            if current == 1:
                raise RetryableTaskError("temporary")
            return {"ok": True}

        result = WorkflowExecutor(max_attempts=2).run(
            [TaskDefinition("retry", (), sometimes_fails)]
        )
        self.assertTrue(result.succeeded)
        self.assertEqual(result.records["retry"].attempts, 2)

    def test_failed_task_blocks_dependents(self) -> None:
        result = WorkflowExecutor().run(
            [
                TaskDefinition("failure", (), lambda _: 1 / 0),
                TaskDefinition("dependent", ("failure",), lambda _: {"bad": True}),
            ]
        )
        self.assertFalse(result.succeeded)
        self.assertEqual(result.records["failure"].state, TaskState.FAILED)
        self.assertEqual(result.records["dependent"].state, TaskState.BLOCKED)

    def test_cycle_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "cycle"):
            WorkflowExecutor().run(
                [
                    TaskDefinition("a", ("b",), lambda _: {}),
                    TaskDefinition("b", ("a",), lambda _: {}),
                ]
            )

    def test_unknown_dependency_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "unknown dependencies"):
            WorkflowExecutor().run([TaskDefinition("a", ("missing",), lambda _: {})])

    def test_non_dictionary_agent_output_fails_explicitly(self) -> None:
        result = WorkflowExecutor().run([TaskDefinition("bad", (), lambda _: "not a dict")])
        self.assertEqual(result.records["bad"].state, TaskState.FAILED)
        self.assertIn("dictionary", result.records["bad"].error)


if __name__ == "__main__":
    unittest.main()
