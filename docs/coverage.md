# Assignment Coverage and Acceptance Evidence

The prototype uses this map to avoid claiming coverage without an artifact or check.

| Assignment requirement | Prototype implementation | Evidence |
|---|---|---|
| Interpret intent, normalize requirements, identify ambiguity | Requirement analyst and clarification IDs | `input/normalized-requirement.json`; `tests/test_intake.py` |
| Decompose into actionable tasks and dependencies | Task planner emits IDs and `depends_on` edges | `plan/tasks.json`; `validation/planning-validation.json` |
| Brownfield module/API/data-flow reasoning | Bounded read-only repository scan; architecture includes repository context | `repo-analysis/findings.json`; `tests/test_repository.py` |
| Meaningful orchestration, dependencies, cross-step coordination | Concurrent architecture/risk tasks join before planning; generation fans out and validation joins | `orchestration/planning-execution.json`; `orchestration/generation-execution.json`; `tests/test_orchestration.py` |
| Error handling and recovery | Retry only retryable errors; failure and dependent-blocking states | `tests/test_orchestration.py` |
| Production-style engineering outputs | Runnable URL API, OpenAPI contract, test plan, architecture docs, summary | `generated/url_shortener/`, `design/openapi.yaml`, `tests/`, `docs/` |
| Risks, trade-offs, failures, validation, guardrails | Risk register, test reports, safe isolated output, explicit approval | `risk/risk-register.json`, `validation/`, `engineering-summary.md` |
| Controlled autonomy and human oversight | Clarification gate plus explicit `--approve-plan`; no repository mutation | `orchestration/final-state.json`; CLI integration tests |
| Final structured engineering summary | Plan, rationale, artifacts, risk, assumptions, limitations, validation | `engineering-summary.md` |
| Runnable system accepting requirements | `python run.py --requirement ...` or `--requirement-file ...` | `README.md`; `tests/test_cli.py` |
| Mandatory URL shortener with APIs, persistence, analytics | Built-in HTTP API and SQLite event persistence | `generated/url_shortener/`, OpenAPI, generated service integration tests |
| Architecture overview, scenarios, setup, testing approach | Documentation and executable example inputs | `docs/architecture.md`, `examples/README.md`, `README.md` |

## Scope boundary

This is a deterministic offline prototype. It delivers a complete executable path for the mandatory URL-shortener scenario and structured, reviewable plans for other requests. It does not automatically produce arbitrary domain-specific production implementations. Domain-specific rules and acceptance criteria must be supplied, and generated designs still require engineering review.
