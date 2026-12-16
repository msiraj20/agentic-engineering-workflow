from __future__ import annotations

import json
import re
import secrets
from datetime import datetime
from pathlib import Path
from typing import Any


RUN_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")


def create_run_directory(output_root: str, run_id: str | None = None) -> tuple[Path, str]:
    root = Path(output_root).expanduser().resolve()
    if root.exists() and not root.is_dir():
        raise ValueError(f"Output path is not a directory: {root}")
    root.mkdir(parents=True, exist_ok=True)

    if run_id is not None and not RUN_ID_PATTERN.fullmatch(run_id):
        raise ValueError("Run ID must be 1-64 letters, numbers, dots, underscores, or hyphens.")
    actual_id = run_id or (
        datetime.now().astimezone().strftime("%Y%m%d-%H%M%S")
        + "-"
        + secrets.token_hex(3)
    )
    run_directory = root / actual_id
    try:
        run_directory.mkdir(exist_ok=False)
    except FileExistsError as error:
        raise FileExistsError(
            f"Run folder already exists and will not be overwritten: {run_directory}"
        ) from error
    return run_directory, actual_id


def write_text(run_directory: Path, relative_path: str, content: str) -> Path:
    return _write(run_directory, relative_path, content)


def write_json(run_directory: Path, relative_path: str, value: Any) -> Path:
    return _write(
        run_directory,
        relative_path,
        json.dumps(value, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
    )


def _write(run_directory: Path, relative_path: str, content: str) -> Path:
    target = (run_directory / relative_path).resolve()
    if not target.is_relative_to(run_directory.resolve()):
        raise ValueError("Artifact path must remain inside the run directory.")
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(content)
    return target


def write_planning_artifacts(
    run_directory: Path,
    run_id: str,
    requirement: str,
    workflow_records: dict[str, Any],
    workflow_outputs: dict[str, dict[str, Any]],
    status: str,
) -> None:
    normalized = workflow_outputs["requirement_analysis"]
    write_text(run_directory, "input/original-requirement.txt", requirement.rstrip() + "\n")
    write_json(run_directory, "input/normalized-requirement.json", normalized)
    write_json(run_directory, "repo-analysis/findings.json", workflow_outputs["repository_analysis"])
    write_json(run_directory, "design/architecture.json", workflow_outputs["architecture"])
    write_json(run_directory, "risk/risk-register.json", workflow_outputs["risk_assessment"])
    write_json(run_directory, "plan/tasks.json", workflow_outputs["task_decomposition"])
    write_json(
        run_directory,
        "orchestration/planning-execution.json",
        {key: value.to_dict() for key, value in workflow_records.items()},
    )
    write_json(
        run_directory,
        "run.json",
        {
            "run_id": run_id,
            "status": status,
            "created_at": datetime.now().astimezone().isoformat(),
            "source_repository_modified": False,
            "workflow_mode": "deterministic-offline",
        },
    )


def write_final_summary(
    run_directory: Path,
    status: str,
    normalized: dict[str, Any],
    risks: dict[str, Any],
    validation: dict[str, Any] | None = None,
) -> None:
    questions = normalized["open_questions"]
    assumptions = normalized["assumptions"]
    lines = [
        "# Engineering Summary",
        "",
        f"**Run status:** {status}",
        "",
        "## Requirement",
        "",
        normalized["normalized"],
        "",
        "## Implementation plan and rationale",
        "",
        "The workflow analyzes the requirement and any supplied repository, builds an architecture and risk register, then decomposes the work into dependent tasks. Generation is approved separately and remains isolated in this run folder.",
        "",
        "## Generated artifacts",
        "",
        "- `input/`: original and normalized requirement.",
        "- `repo-analysis/`: read-only repository findings.",
        "- `design/`: architecture proposal and API contract (when generated).",
        "- `plan/`: dependency-aware task plan.",
        "- `risk/`: risks and trade-offs.",
        "- `generated/`: generated runnable service when the URL-shortener use case is detected.",
        "- `tests/`: test plan and generated service integration tests when applicable.",
        "- `validation/`: validation status and output.",
        "",
        "## Risks and trade-offs",
        "",
    ]
    for item in risks["risks"]:
        lines.append(f"- **{item['severity'].upper()} — {item['risk']}** {item['mitigation']}")
    for tradeoff in risks["tradeoffs"]:
        lines.append(f"- Trade-off: {tradeoff}")
    lines.extend(["", "## Assumptions and limitations", ""])
    lines.extend([f"- {value}" for value in assumptions] or ["- No domain assumptions recorded."])
    lines.append("- This deterministic offline prototype does not use an LLM and does not autonomously implement arbitrary software requirements.")
    if questions:
        lines.extend(["", "## Clarification required", ""])
        lines.extend([f"- **{item['id']}**: {item['question']} — {item['reason']}" for item in questions])
    if validation is not None:
        lines.extend(["", "## Validation", ""])
        lines.append(f"Validation status: **{validation['status']}**.")
        lines.extend([f"- {item}" for item in validation.get("checks", [])])
    lines.append("")
    write_text(run_directory, "engineering-summary.md", "\n".join(lines))
