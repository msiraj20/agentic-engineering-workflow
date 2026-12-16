from __future__ import annotations

import re
from typing import Any


class RequirementAnalyzer:
    def analyze(
        self, requirement: str, answers: dict[str, str] | None = None
    ) -> dict[str, Any]:
        original = requirement.strip()
        if not original:
            raise ValueError("Requirement must not be empty.")

        normalized = re.sub(r"\s+", " ", original)
        lowered = normalized.casefold()
        capabilities = [
            capability
            for keywords, capability in (
                (("api", "endpoint", "service"), "api"),
                (("persist", "database", "storage"), "persistence"),
                (("analytics", "metric", "reporting"), "analytics"),
                (("alert", "notify"), "alerting"),
                (("recommend", "recommendation"), "decision_support"),
                (("pension", "retirement"), "calculation"),
            )
            if any(word in lowered for word in keywords)
        ]
        questions: list[dict[str, str]] = []
        assumptions: list[str] = []

        def clarify(question_id: str, question: str, reason: str) -> None:
            answer = (answers or {}).get(question_id, "").strip()
            if answer:
                assumptions.append(f"User clarification ({question_id}): {answer}")
            else:
                questions.append(
                    {"id": question_id, "question": question, "reason": reason}
                )

        if "stock" in lowered and any(
            word in lowered for word in ("recommend", "recommender", "investment")
        ):
            clarify(
                "stock_domain",
                "Does 'stock' mean publicly traded equities or inventory stock?",
                "The domain changes data sources, safety constraints, and system design.",
            )
        if any(word in lowered for word in ("pension", "retirement benefit")):
            clarify(
                "pension_rules",
                "Which jurisdiction and pension-plan formula should the service apply?",
                "Pension calculations depend on jurisdiction- and plan-specific rules.",
            )
        if "inventory" in lowered and any(
            word in lowered for word in ("alert", "overstock", "understock", "reorder")
        ):
            clarify(
                "inventory_policy",
                "What thresholds, locations, and source of inventory data should alerts use?",
                "Alert criteria cannot be safely inferred from the request alone.",
            )

        if not questions:
            if "url shortener" in lowered or "short url" in lowered:
                assumptions.extend(
                    [
                        "Demo scope uses HTTP/HTTPS destinations and SQLite for local execution.",
                        "Authentication, multi-region deployment, and abuse prevention are out of scope for the demo.",
                    ]
                )
            elif "stock" in lowered and "stock_domain" not in (answers or {}):
                assumptions.append("The meaning of stock remains unresolved.")

        category = (
            "brownfield"
            if any(word in lowered for word in ("existing", "current codebase", "in the repo"))
            else "greenfield"
        )
        return {
            "original": original,
            "normalized": normalized,
            "category": category,
            "capabilities": capabilities,
            "clarifications": answers or {},
            "open_questions": questions,
            "assumptions": assumptions,
        }
