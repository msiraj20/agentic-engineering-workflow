from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from typing import Any


def validate_plan(
    normalized_requirement: dict[str, Any],
    task_plan: dict[str, Any],
) -> dict[str, Any]:
    checks: list[str] = []
    failures: list[str] = []
    if normalized_requirement.get("normalized"):
        checks.append("PASS: normalized requirement is non-empty.")
    else:
        failures.append("Normalized requirement is empty.")

    tasks = task_plan.get("tasks")
    if not isinstance(tasks, list) or not tasks:
        failures.append("Task plan must contain at least one task.")
    else:
        ids = [task.get("id") for task in tasks if isinstance(task, dict)]
        if len(ids) != len(tasks) or any(not isinstance(task_id, str) for task_id in ids):
            failures.append("Every task must have a string ID.")
        elif len(set(ids)) != len(ids):
            failures.append("Task IDs must be unique.")
        else:
            known = set(ids)
            for task in tasks:
                dependencies = task.get("depends_on")
                if (
                    not isinstance(dependencies, list)
                    or any(not isinstance(dependency, str) for dependency in dependencies)
                    or set(dependencies) - known
                ):
                    failures.append(f"Task '{task['id']}' has invalid dependencies.")
                    break
            if not failures:
                visiting: set[str] = set()
                visited: set[str] = set()
                by_id = {task["id"]: task for task in tasks}

                def visit(task_id: str) -> None:
                    if task_id in visiting:
                        raise ValueError(f"dependency cycle includes '{task_id}'")
                    if task_id in visited:
                        return
                    visiting.add(task_id)
                    for dependency in by_id[task_id]["depends_on"]:
                        visit(dependency)
                    visiting.remove(task_id)
                    visited.add(task_id)

                try:
                    for task_id in by_id:
                        visit(task_id)
                    checks.append("PASS: task IDs and acyclic dependency references are valid.")
                except ValueError as error:
                    failures.append(str(error))

    questions = normalized_requirement.get("open_questions", [])
    if questions:
        checks.append(
            f"PASS: {len(questions)} blocking clarification(s) surfaced; generation must remain paused."
        )
        status = "passed_with_open_questions"
    else:
        checks.append("PASS: no blocking clarification remains.")
        status = "passed"
    if failures:
        status = "failed"
    return {"status": status, "checks": checks, "failures": failures}


def validate_run(run_directory: Path) -> dict[str, Any]:
    checks: list[str] = []
    failures: list[str] = []
    required = [
        "input/original-requirement.txt",
        "input/normalized-requirement.json",
        "plan/tasks.json",
        "design/architecture.json",
        "risk/risk-register.json",
    ]
    for relative in required:
        if (run_directory / relative).is_file():
            checks.append(f"PASS: required artifact exists: {relative}")
        else:
            failures.append(f"Missing required artifact: {relative}")

    service_directory = run_directory / "generated" / "url_shortener"
    if service_directory.is_dir():
        checks.append("PASS: URL shortener service generated.")
        environment = os.environ.copy()
        environment["PYTHONDONTWRITEBYTECODE"] = "1"
        try:
            completed = subprocess.run(
                [sys.executable, "-m", "unittest", "-v", "test_app"],
                cwd=service_directory,
                env=environment,
                capture_output=True,
                text=True,
                timeout=60,
                check=False,
            )
            output = (completed.stdout + completed.stderr).strip()
            (run_directory / "validation").mkdir(parents=True, exist_ok=True)
            (run_directory / "validation" / "test-output.txt").write_text(
                output + "\n", encoding="utf-8"
            )
            if completed.returncode == 0:
                checks.append("PASS: generated URL shortener unit/integration tests.")
            else:
                failures.append(
                    f"Generated URL shortener tests failed (exit {completed.returncode})."
                )
        except subprocess.TimeoutExpired as error:
            failures.append(f"Generated URL shortener tests timed out after {error.timeout}s.")
        except OSError as error:
            failures.append(f"Could not start generated URL shortener tests: {error}")
    else:
        checks.append(
            "INFO: no executable service generated for this requirement; domain-specific implementation remains review work."
        )

    result = {
        "status": "failed" if failures else "passed_with_limits",
        "checks": checks,
        "failures": failures,
    }
    if service_directory.is_dir() and not failures:
        result["status"] = "passed"
    return result
