# Example Scenarios

Run these commands from PowerShell after creating the prototype. Each command produces a unique run folder and records planning/validation evidence. Reusing an explicit run ID fails instead of overwriting.

## 1. Greenfield: URL shortener

Input: `greenfield-url-shortener.txt`

```powershell
python run.py --requirement-file examples\greenfield-url-shortener.txt --output examples\sample_outputs --run-id greenfield-url-shortener --approve-plan
```

Expected outcome: `passed`. The plan contains contract, implementation, analytics, tests, and release-validation tasks with dependency edges. Architecture/risk analysis run independently and join before decomposition; contract/code/test/docs generation run independently and join at validation. The output includes a runnable API, OpenAPI contract, SQLite-backed links and click events, integration tests, and a validation log.

## 2. Brownfield: existing order API

Input: `brownfield-order-api.txt`; sample repository: `sample_repo\`.

```powershell
python run.py --requirement-file examples\brownfield-order-api.txt --repo examples\sample_repo --output examples\sample_outputs --run-id brownfield-order-api --approve-plan
```

Expected outcome: `passed_with_limits`. Repository analysis identifies the Python manifest, API source path, and test path without modifying or copying source files. The plan includes compatibility, idempotency, persistence, and integration-test work. Since this requirement has no built-in code-generation template, the output contains a review scaffold and draft API intent rather than fabricated changes; validation records this limitation.

## 3. Ambiguous: stock recommender

Input: `ambiguous-stock-recommender.txt`

```powershell
python run.py --requirement-file examples\ambiguous-stock-recommender.txt --output examples\sample_outputs --run-id ambiguous-stock
```

Expected outcome: `awaiting_clarification`. The system asks whether “stock” means publicly traded equities or inventory, validates and saves the task plan, and blocks generation. To continue, put an answer in a JSON file such as:

```json
{
  "stock_domain": "publicly traded equities"
}
```

Then rerun with `--answers-file examples\stock-answers.json --approve-plan` and a new run ID. Even after clarification, the offline prototype creates a review scaffold—not a financial recommender. A real recommender requires approved data sources, investment horizon, evaluation methodology, risk assumptions, and domain review.

The same intake gate applies to additional examples:

- Pension calculations pause for a jurisdiction and approved plan formula.
- Inventory alerting pauses for thresholds, locations, and inventory data source.
- A clarified equities recommender adds explicit model/data evaluation and decision-boundary risks.

## Expected artifacts and validation

Every run contains `validation/planning-validation.json`. Approved runs also contain `validation/test-output.txt` for the URL-shortener integration suite, or an explicit note that no executable template applies. `engineering-summary.md` records generated artifacts, risks, assumptions, limitations, and validation outcome. These examples are intended to be run locally; do not treat the documented expected statuses as substitutes for the run's actual recorded results.
