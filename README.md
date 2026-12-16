# Agentic Engineering Workflow Prototype

This prototype turns a plain-language software requirement into a reviewable engineering package. It runs locally on Python 3.12+ and uses only the Python standard library.

## Run

From PowerShell:

```powershell
cd C:\AP
python run.py --requirement "Build a scalable URL shortener service with APIs, persistence, and analytics" --approve-plan
```

Provide a brownfield repository as read-only context:

```powershell
python run.py --requirement "Add click analytics to the existing shortener" --repo "C:\src\url-shortener" --approve-plan
```

Long requirements can be read from a file:

```powershell
python run.py --requirement-file "C:\requirements\feature.txt" --approve-plan
```

By default, each run is written to a unique folder beneath `C:\AP\runs`. Override the parent folder with `--output`. Existing run folders are never overwritten. Omitting `--approve-plan` stops after analysis and planning; pass it to approve generation into the isolated run folder. The source repository is never modified.

Start the generated URL shortener:

```powershell
cd C:\AP\runs\<run-id>\generated\url_shortener
python app.py
```

The service listens on `http://127.0.0.1:8080`. Its OpenAPI contract is included in the run output.

## Workflow

Requirement analysis and repository inspection feed architecture and risk agents. Architecture and risk assessment run independently; task planning joins their results. Approved plans fan out into code, contract, test-plan, and documentation generation. Validation gates the final summary. The DAG runner records task state, dependencies, attempts, timing, and failures; failed dependencies block downstream work.

This is a deterministic, offline prototype, not an LLM-backed autonomous coding agent. It produces general engineering plans and artifacts and includes a working URL-shortener implementation as the mandatory end-to-end example. It does not claim to implement arbitrary requirements without domain-specific code-generation support.

## Tests

```powershell
cd C:\AP
python -B -m unittest discover -s tests -v
```

Tests cover requirement intake, repository safety, DAG sequencing and failure recovery, unique run folders, and the URL API's successful and negative paths.

See `docs/architecture.md`, `docs/coverage.md`, and `examples/` for the architecture, assignment coverage map, and sample scenarios.
