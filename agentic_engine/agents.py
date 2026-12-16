from __future__ import annotations

from typing import Any

from .models import TaskDefinition
from .orchestration import WorkflowExecutor, WorkflowResult
from .intake import RequirementAnalyzer
from .repository import RepositoryAnalyzer


def build_planning_workflow(
    requirement: str,
    repo_path: str | None,
    answers: dict[str, str],
) -> list[TaskDefinition]:
    analyzer = RequirementAnalyzer()
    repository_analyzer = RepositoryAnalyzer()

    def analyze(_: dict[str, dict[str, Any]]) -> dict[str, Any]:
        return analyzer.analyze(requirement, answers)

    def inspect(context: dict[str, dict[str, Any]]) -> dict[str, Any]:
        normalized = context["requirement_analysis"]
        return repository_analyzer.analyze(repo_path, normalized["normalized"])

    def architecture(context: dict[str, dict[str, Any]]) -> dict[str, Any]:
        request = context["requirement_analysis"]
        repo = context["repository_analysis"]
        focus = ", ".join(request["capabilities"]) or "core service behavior"
        repository_context = (
            f"Brownfield: inspect {len(repo['relevant_files'])} relevant source paths "
            f"and {len(repo['manifests'])} build manifests before changing interfaces."
            if repo["provided"]
            else "Greenfield: begin with a small independently deployable service boundary."
        )
        return {
            "title": "Proposed system architecture",
            "context": repository_context,
            "components": [
                "API boundary with validated request/response contracts",
                "Domain service containing business rules",
                "Persistence adapter with an explicit data model",
                "Observability and analytics pipeline separated from request handling",
                "Automated tests and a validation gate before release",
            ],
            "data_flow": [
                "Client request -> API validation -> domain service",
                "Domain service -> persistence transaction",
                "Business event -> analytics/observability sink",
                "Automated checks -> reviewable validation report",
            ],
            "quality_attributes": [
                "Scale stateless API workers horizontally",
                "Keep persistence and event-delivery failure modes explicit",
                f"Prioritize {focus} without assuming unspecified business rules",
            ],
            "repository_context": repo,
        }

    def assess_risks(context: dict[str, dict[str, Any]]) -> dict[str, Any]:
        request = context["requirement_analysis"]
        risks = [
            {
                "risk": "Unspecified non-functional targets may make scalability claims untestable.",
                "mitigation": "Record expected throughput, latency, availability, and retention as open decisions.",
                "severity": "medium",
            },
            {
                "risk": "Generated changes may conflict with existing conventions or compatibility requirements.",
                "mitigation": "Use repository findings, produce an isolated diff, and require human review before applying.",
                "severity": "high" if request["category"] == "brownfield" else "low",
            },
            {
                "risk": "Domain rules inferred from prose may be incomplete or unsafe.",
                "mitigation": "Surface assumptions and block generation when domain-critical questions remain unanswered.",
                "severity": "high",
            },
            {
                "risk": "Local demo infrastructure does not prove production-scale behavior.",
                "mitigation": "Separate demo validation from load, resilience, security, and deployment testing.",
                "severity": "medium",
            },
        ]
        if request["capabilities"] and "decision_support" in request["capabilities"]:
            risks.append(
                {
                    "risk": "A recommender may be mistaken for an authoritative or personalized financial decision.",
                    "mitigation": "Require data provenance, evaluation against baselines, uncertainty reporting, and explicit decision boundaries.",
                    "severity": "high",
                }
            )
        return {"risks": risks, "tradeoffs": [
            "A local SQLite demo favors easy evaluation over multi-region write scalability.",
            "Deterministic offline agents improve reproducibility but do not replace expert review or a domain model.",
        ]}

    def decompose(context: dict[str, dict[str, Any]]) -> dict[str, Any]:
        architecture_output = context["architecture"]
        return {
            "tasks": [
                {"id": "define-contract", "title": "Define API and data contracts", "depends_on": []},
                {"id": "implement-domain", "title": "Implement domain behavior and persistence", "depends_on": ["define-contract"]},
                {"id": "add-analytics", "title": "Add analytics and observability", "depends_on": ["implement-domain"]},
                {"id": "write-tests", "title": "Add unit, integration, and negative tests", "depends_on": ["define-contract", "implement-domain", "add-analytics"]},
                {"id": "validate-release", "title": "Validate artifacts and document release risks", "depends_on": ["write-tests"]},
            ],
            "execution_notes": [
                "Architecture and risk assessment ran as independent tasks and joined before decomposition.",
                "Contract design can proceed independently from risk-register authoring.",
                f"Plan aligns to {len(architecture_output['components'])} proposed architecture components.",
                "Implementation and generated files remain isolated from a supplied source repository.",
            ],
        }

    return [
        TaskDefinition("requirement_analysis", (), analyze),
        TaskDefinition("repository_analysis", ("requirement_analysis",), inspect),
        TaskDefinition("architecture", ("requirement_analysis", "repository_analysis"), architecture),
        TaskDefinition("risk_assessment", ("requirement_analysis", "repository_analysis"), assess_risks),
        TaskDefinition("task_decomposition", ("architecture", "risk_assessment"), decompose),
    ]


def run_planning_workflow(
    requirement: str,
    repo_path: str | None,
    answers: dict[str, str],
) -> WorkflowResult:
    return WorkflowExecutor(max_workers=4).run(
        build_planning_workflow(requirement, repo_path, answers)
    )
