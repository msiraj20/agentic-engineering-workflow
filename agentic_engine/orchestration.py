from __future__ import annotations

from concurrent.futures import FIRST_COMPLETED, Future, ThreadPoolExecutor, wait
from dataclasses import dataclass
from typing import Any

from .models import (
    RetryableTaskError,
    TaskDefinition,
    TaskRecord,
    TaskState,
)


@dataclass
class WorkflowResult:
    records: dict[str, TaskRecord]
    outputs: dict[str, dict[str, Any]]

    @property
    def succeeded(self) -> bool:
        return all(record.state == TaskState.SUCCEEDED for record in self.records.values())


class WorkflowExecutor:
    def __init__(self, max_workers: int = 4, max_attempts: int = 2):
        if max_workers < 1 or max_attempts < 1:
            raise ValueError("max_workers and max_attempts must be positive.")
        self.max_workers = max_workers
        self.max_attempts = max_attempts

    @staticmethod
    def _validate(tasks: list[TaskDefinition]) -> dict[str, TaskDefinition]:
        by_id = {task.task_id: task for task in tasks}
        if len(by_id) != len(tasks):
            raise ValueError("Task IDs must be unique.")
        for task in tasks:
            unknown = set(task.dependencies) - by_id.keys()
            if unknown:
                raise ValueError(
                    f"Task '{task.task_id}' has unknown dependencies: {sorted(unknown)}"
                )
            if task.task_id in task.dependencies:
                raise ValueError(f"Task '{task.task_id}' cannot depend on itself.")

        visiting: set[str] = set()
        visited: set[str] = set()

        def visit(task_id: str) -> None:
            if task_id in visiting:
                raise ValueError(f"Dependency cycle includes task '{task_id}'.")
            if task_id in visited:
                return
            visiting.add(task_id)
            for dependency in by_id[task_id].dependencies:
                visit(dependency)
            visiting.remove(task_id)
            visited.add(task_id)

        for task_id in by_id:
            visit(task_id)
        return by_id

    def run(self, tasks: list[TaskDefinition]) -> WorkflowResult:
        by_id = self._validate(tasks)
        records = {
            task_id: TaskRecord(task_id, list(task.dependencies))
            for task_id, task in by_id.items()
        }
        outputs: dict[str, dict[str, Any]] = {}
        pending = set(by_id)
        running: dict[Future[dict[str, Any]], tuple[str, int]] = {}

        with ThreadPoolExecutor(max_workers=self.max_workers) as pool:
            while pending or running:
                for task_id in list(pending):
                    dependencies = by_id[task_id].dependencies
                    if any(
                        records[dependency].state
                        in {TaskState.FAILED, TaskState.BLOCKED}
                        for dependency in dependencies
                    ):
                        records[task_id].state = TaskState.BLOCKED
                        records[task_id].error = "A dependency did not succeed."
                        pending.remove(task_id)

                ready = [
                    task_id
                    for task_id in sorted(pending)
                    if all(
                        records[dependency].state == TaskState.SUCCEEDED
                        for dependency in by_id[task_id].dependencies
                    )
                ]
                while ready and len(running) < self.max_workers:
                    task_id = ready.pop(0)
                    pending.remove(task_id)
                    record = records[task_id]
                    record.state = TaskState.RUNNING
                    record.attempts += 1
                    context = {
                        dependency: outputs[dependency]
                        for dependency in by_id[task_id].dependencies
                    }
                    future = pool.submit(by_id[task_id].action, context)
                    running[future] = (task_id, record.attempts)

                if not running:
                    if pending:
                        for task_id in pending:
                            records[task_id].state = TaskState.BLOCKED
                            records[task_id].error = "No runnable task remains."
                        pending.clear()
                    continue

                completed, _ = wait(running, return_when=FIRST_COMPLETED)
                for future in completed:
                    task_id, attempt = running.pop(future)
                    record = records[task_id]
                    try:
                        output = future.result()
                        if not isinstance(output, dict):
                            raise TypeError("Task action must return a dictionary.")
                        outputs[task_id] = output
                        record.output = output
                        record.state = TaskState.SUCCEEDED
                    except RetryableTaskError as error:
                        if attempt < self.max_attempts:
                            record.state = TaskState.PENDING
                            record.error = str(error)
                            pending.add(task_id)
                        else:
                            record.state = TaskState.FAILED
                            record.error = str(error)
                    except Exception as error:
                        record.state = TaskState.FAILED
                        record.error = f"{type(error).__name__}: {error}"

        return WorkflowResult(records, outputs)
