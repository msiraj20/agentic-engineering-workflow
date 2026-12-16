from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import StrEnum
from typing import Any, Callable


class TaskState(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    BLOCKED = "blocked"


class RetryableTaskError(Exception):
    """Raised only when retrying a task may reasonably succeed."""


TaskAction = Callable[[dict[str, dict[str, Any]]], dict[str, Any]]


@dataclass(frozen=True)
class TaskDefinition:
    task_id: str
    dependencies: tuple[str, ...]
    action: TaskAction


@dataclass
class TaskRecord:
    task_id: str
    dependencies: list[str]
    state: TaskState = TaskState.PENDING
    attempts: int = 0
    output: dict[str, Any] = field(default_factory=dict)
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        value = asdict(self)
        value["state"] = self.state.value
        return value
