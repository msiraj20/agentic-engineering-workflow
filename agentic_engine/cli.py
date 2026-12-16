from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path
from typing import Any

from .agents import run_planning_workflow
from .artifacts import (
    create_run_directory,
    write_final_summary,
    write_json,
    write_planning_artifacts,
    write_text,
)
from .models import TaskDefinition
from .orchestration import WorkflowExecutor
from .validation import validate_plan, validate_run


OPENAPI_URL_SHORTENER = """openapi: 3.0.3
info:
  title: URL Shortener API
  version: 1.0.0
  description: Local demonstration API; authentication and rate limiting are out of scope.
servers:
  - url: http://127.0.0.1:8080
paths:
  /api/urls:
    post:
      summary: Create a short URL
      requestBody:
        required: true
        content:
          application/json:
            schema:
              type: object
              required: [url]
              properties:
                url:
                  type: string
                  format: uri
                code:
                  type: string
                  minLength: 4
                  maxLength: 32
      responses:
        "201":
          description: Short URL created
        "400":
          description: Invalid request
        "409":
          description: Custom code is already in use
  /{code}:
    get:
      summary: Redirect to the destination and record a click
      parameters:
        - in: path
          name: code
          required: true
          schema:
            type: string
      responses:
        "302":
          description: Redirect
        "404":
          description: Short code not found
  /api/urls/{code}/analytics:
    get:
      summary: Get click analytics for a short URL
      parameters:
        - in: path
          name: code
          required: true
          schema:
            type: string
      responses:
        "200":
          description: Analytics summary
        "404":
          description: Short code not found
  /health:
    get:
      summary: Check service and persistence availability
      responses:
        "200":
          description: Service is healthy
        "503":
          description: Persistence unavailable
"""


def build_generation_workflow(
    run_directory: Path,
    normalized: dict[str, Any],
    architecture: dict[str, Any],
    task_plan: dict[str, Any],
    risks: dict[str, Any],
) -> list[TaskDefinition]:
    is_url_shortener = (
        "url shortener" in normalized["normalized"].casefold()
        or "short url" in normalized["normalized"].casefold()
    )
    template = Path(__file__).parent / "templates" / "url_shortener"

    def generate_code(_: dict[str, dict[str, Any]]) -> dict[str, Any]:
        target = run_directory / "generated" / "url_shortener"
        target.parent.mkdir(parents=True, exist_ok=True)
        if is_url_shortener:
            shutil.copytree(template, target)
            return {"generated": True, "path": str(target), "kind": "url_shortener_demo"}
        path = write_text(
            run_directory,
            "generated/implementation-not-generated.txt",
            "No executable implementation template matches this requirement. "
            "The plan, proposed architecture, API intent, and test strategy are provided "
            "for human review; domain-specific implementation is not fabricated.\n",
        )
        return {"generated": False, "path": str(path), "kind": "review_scaffold"}

    def generate_contract(_: dict[str, dict[str, Any]]) -> dict[str, Any]:
        if is_url_shortener:
            path = write_text(run_directory, "design/openapi.yaml", OPENAPI_URL_SHORTENER)
        else:
            path = write_json(
                run_directory,
                "design/api-contract.json",
                {
                    "status": "draft",
                    "source": "requirement-derived; human review required",
                    "operations": [],
                    "next_step": "Confirm domain entities, authorization, error semantics, and acceptance criteria before fixing endpoint shapes.",
                },
            )
        return {"path": str(path)}

    def generate_test_design(_: dict[str, dict[str, Any]]) -> dict[str, Any]:
        cases = [
            {"category": "positive", "case": "Valid input follows the expected business flow."},
            {"category": "negative", "case": "Missing, malformed, or invalid input is rejected explicitly."},
            {"category": "boundary", "case": "Limits, duplicate requests, and empty states are covered."},
            {"category": "resilience", "case": "Persistence or dependency failures are visible and do not report false success."},
            {"category": "integration", "case": "API, domain behavior, persistence, and analytics agree end to end."},
        ]
        path = write_json(
            run_directory,
            "tests/test-plan.json",
            {"strategy": "unit + integration + negative + boundary", "cases": cases},
        )
        return {"path": str(path)}

    def generate_docs(_: dict[str, dict[str, Any]]) -> dict[str, Any]:
        lines = [
            "# Proposed Architecture",
            "",
            architecture["context"],
            "",
            "## Components",
            "",
        ]
        lines.extend(f"- {component}" for component in architecture["components"])
        lines.extend(["", "## Data flow", ""])
        lines.extend(f"{index}. {step}" for index, step in enumerate(architecture["data_flow"], 1))
        lines.extend(["", "## Execution plan", ""])
        lines.extend(
            f"- `{task['id']}`: {task['title']} (depends on: "
            f"{', '.join(task['depends_on']) or 'none'})."
            for task in task_plan["tasks"]
        )
        lines.extend(["", "## Risks to review", ""])
        lines.extend(f"- {risk['severity'].upper()}: {risk['risk']}" for risk in risks["risks"])
        path = write_text(run_directory, "docs/architecture.md", "\n".join(lines) + "\n")
        return {"path": str(path)}

    def validate(context: dict[str, dict[str, Any]]) -> dict[str, Any]:
        result = validate_run(run_directory)
        return {
            **result,
            "generation_dependencies": sorted(context),
        }

    return [
        TaskDefinition("code_generation", (), generate_code),
        TaskDefinition("contract_generation", (), generate_contract),
        TaskDefinition("test_design", (), generate_test_design),
        TaskDefinition("documentation_generation", (), generate_docs),
        TaskDefinition(
            "artifact_validation",
            ("code_generation", "contract_generation", "test_design", "documentation_generation"),
            validate,
        ),
    ]


def _read_answers(path: str | None) -> dict[str, str]:
    if path is None:
        return {}
    value = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(value, dict) or any(
        not isinstance(key, str) or not isinstance(answer, str)
        for key, answer in value.items()
    ):
        raise ValueError("Answers file must be a JSON object mapping question IDs to text answers.")
    return value


def _read_requirement(args: argparse.Namespace) -> str:
    if args.requirement is not None:
        return args.requirement
    return Path(args.requirement_file).read_text(encoding="utf-8")


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Turn a software requirement into a reviewable engineering package."
    )
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--requirement", help="Requirement text.")
    source.add_argument("--requirement-file", help="UTF-8 text file containing the requirement.")
    parser.add_argument("--repo", help="Existing repository to inspect read-only.")
    parser.add_argument(
        "--output",
        default=str(Path(__file__).resolve().parent.parent / "runs"),
        help="Parent directory for unique run folders (default: C:\\AP\\runs).",
    )
    parser.add_argument("--run-id", help="Optional unique run folder name; existing IDs are rejected.")
    parser.add_argument("--answers-file", help="JSON object of clarification IDs to answers.")
    parser.add_argument(
        "--approve-plan",
        action="store_true",
        help="Approve generation into the isolated run folder after reviewing the plan.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        requirement = _read_requirement(args)
        answers = _read_answers(args.answers_file)
        planning = run_planning_workflow(requirement, args.repo, answers)
        if not planning.succeeded:
            errors = [
                f"{task_id}: {record.error}"
                for task_id, record in planning.records.items()
                if record.state.value in {"failed", "blocked"}
            ]
            raise RuntimeError("Planning workflow failed: " + "; ".join(errors))

        normalized = planning.outputs["requirement_analysis"]
        plan_validation = validate_plan(
            normalized,
            planning.outputs["task_decomposition"],
        )
        if plan_validation["status"] == "failed":
            raise RuntimeError(
                "Plan validation failed: " + "; ".join(plan_validation["failures"])
            )
        if normalized["open_questions"]:
            status = "awaiting_clarification"
        elif not args.approve_plan:
            status = "awaiting_approval"
        else:
            status = "plan_approved"

        run_directory, run_id = create_run_directory(args.output, args.run_id)
        write_planning_artifacts(
            run_directory,
            run_id,
            requirement,
            planning.records,
            planning.outputs,
            status,
        )
        write_json(run_directory, "validation/planning-validation.json", plan_validation)

        if status != "plan_approved":
            write_final_summary(
                run_directory,
                status,
                normalized,
                planning.outputs["risk_assessment"],
                plan_validation,
            )
            write_json(
                run_directory,
                "orchestration/final-state.json",
                {"status": status, "generation_started": False},
            )
            if status == "awaiting_clarification":
                print("Clarification is required before generation:")
                for question in normalized["open_questions"]:
                    print(f"- {question['id']}: {question['question']}")
                print("Supply answers with --answers-file, then review and approve the plan.")
            else:
                print("Plan created; generation was not approved.")
                print("Review the plan, then rerun with --approve-plan and the same requirement.")
            print(f"Run artifacts: {run_directory}")
            return 0

        generation_tasks = build_generation_workflow(
            run_directory,
            normalized,
            planning.outputs["architecture"],
            planning.outputs["task_decomposition"],
            planning.outputs["risk_assessment"],
        )
        generation = WorkflowExecutor(max_workers=4).run(generation_tasks)
        write_json(
            run_directory,
            "orchestration/generation-execution.json",
            {key: value.to_dict() for key, value in generation.records.items()},
        )
        validation = generation.outputs.get("artifact_validation")
        if validation is None:
            failed = [
                f"{task_id}: {record.error}"
                for task_id, record in generation.records.items()
                if record.state.value in {"failed", "blocked"}
            ]
            validation = {
                "status": "failed",
                "checks": [],
                "failures": failed or ["Validation task did not produce a result."],
            }
        overall_status = validation["status"]
        write_final_summary(
            run_directory,
            overall_status,
            normalized,
            planning.outputs["risk_assessment"],
            validation,
        )
        write_json(
            run_directory,
            "orchestration/final-state.json",
            {
                "status": overall_status,
                "generation_approved": True,
                "validation": validation,
                "source_repository_modified": False,
            },
        )
        print(f"Run status: {overall_status}")
        print(f"Run artifacts: {run_directory}")
        if validation["failures"]:
            for failure in validation["failures"]:
                print(f"VALIDATION FAILURE: {failure}", file=sys.stderr)
            return 1
        return 0
    except (OSError, ValueError, RuntimeError, json.JSONDecodeError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
