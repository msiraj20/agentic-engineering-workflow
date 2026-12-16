# Architecture Overview

## Components

- **CLI (`run.py`, `agentic_engine/cli.py`)** accepts a text requirement or file, an optional repository path, clarification answers, an output root, a run ID, and explicit plan approval.
- **Requirement analyst (`intake.py`)** normalizes text, infers a small set of capabilities, records assumptions, and emits blocking questions for ambiguous financial-stock, pension, and inventory requirements.
- **Repository analyst (`repository.py`)** performs bounded, read-only discovery. It excludes common generated folders and secret-like filenames, does not follow directory symlinks, and returns relative paths and build/test signals rather than copying source files.
- **Architecture, risk, and task agents (`agents.py`)** create independent architecture and risk outputs, then join them to create a dependency-aware task plan.
- **DAG executor (`orchestration.py`)** validates task IDs and dependencies, runs ready tasks concurrently, joins dependent outputs, records attempts and states, retries only explicitly retryable failures, and blocks tasks whose dependencies fail.
- **Artifact generator (`cli.py`)** concurrently creates code/review scaffold, contract, test plan, and documentation in a unique run directory.
- **Validator (`validation.py`)** validates the plan and artifacts. For the mandatory shortener, it executes the generated service's unit/integration suite in a subprocess and records output.
- **URL shortener (`agentic_engine/templates/url_shortener/`)** is a runnable Python HTTP API with SQLite persistence, collision-safe short codes, redirects, click analytics, and negative-path responses.

## Execution and control flow

```mermaid
flowchart TD
    I[Requirement input] --> R[Normalize and identify ambiguity]
    R --> S[Read-only repository analysis]
    S --> A[Architecture agent]
    S --> K[Risk agent]
    R --> A
    R --> K
    A --> P[Task decomposition joins architecture and risk]
    K --> P
    P --> V[Validate plan]
    V --> Q{Questions remain?}
    Q -->|Yes| H[Write questions and stop]
    Q -->|No| G{Explicit --approve-plan?}
    G -->|No| H2[Write plan and stop]
    G -->|Yes| C[Code generation]
    G -->|Yes| API[Contract generation]
    G -->|Yes| T[Test design]
    G -->|Yes| D[Documentation]
    C --> X[Validation joins generated artifacts]
    API --> X
    T --> X
    D --> X
    X --> F[Engineering summary and final state]
```

Analysis tasks and independent generation tasks run concurrently. Architecture and risk outputs join before task decomposition; all generated artifacts join at the validation gate. An unresolved domain question blocks generation. `--approve-plan` is an explicit human approval to generate into the run folder. The supplied repository remains read-only; generated changes are never applied to it.

## Run output

Each invocation creates a new folder under `C:\AP\runs` (or the chosen `--output` parent). An existing run ID is rejected. The run includes the original and normalized requirement, repository findings, architecture, risks, task graph, orchestration records, generated artifacts, validation results, final state, and summary. Repository source files are not copied.

## Technical decisions and trade-offs

- Standard-library-only Python keeps setup reproducible and avoids service credentials or external model dependencies.
- The prototype is deterministic and offline, not LLM-backed. It demonstrates agent roles, DAG orchestration, approval, recovery, and validation; arbitrary production code generation is intentionally not claimed.
- SQLite and a threaded local HTTP server make the URL-shortener use case runnable on a developer machine. They do not prove production-scale throughput, distributed consistency, multi-region failover, or operational readiness.
- The demo records click events transactionally in the same SQLite database. A production design should use a managed relational store for URL metadata and an asynchronous durable event pipeline for high-volume analytics.
- Authentication, abuse detection, rate limiting, custom-domain management, link expiration, privacy retention, and horizontal production deployment are out of scope and listed as risks.
- Brownfield analysis is a bounded structural scan and lexical filename match, not full language-server or call-graph reasoning.

## Failure handling and guardrails

- Invalid requirements, paths, answer files, run IDs, and output collisions return clear errors.
- Output files are created with exclusive-create semantics and path containment checks.
- Task failures are recorded; downstream tasks are blocked; only `RetryableTaskError` is retried.
- The analyzer does not execute repository code or follow directory symlinks.
- Generated service tests run only for the built-in trusted template. Arbitrary repository code is never executed by the workflow.
- A failed validation is surfaced in the final state and causes a nonzero CLI exit code.

## Validation strategy

Run `python -B -m unittest discover -s tests -v` from `C:\AP`. The suite covers requirement normalization, ambiguity, repository scanning, output collision/path traversal, DAG parallel joins, retry/failure propagation, and an end-to-end URL-shortener run. The generated service test suite covers creation, redirect and analytics, invalid URLs, malformed JSON, content type, duplicate codes, not-found behavior, persistence failure, and health. These checks are a correctness baseline, not a substitute for load, security, resilience, or deployment testing.
