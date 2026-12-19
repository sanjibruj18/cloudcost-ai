# API Contract v0.1

The agreement between the backend (FastAPI) and the frontend (React). All data is simulated.

- Base URL (local): `http://localhost:8000`
- Live, interactive version: `http://localhost:8000/docs` (the exact field names and example responses)
- Machine-readable version: `docs/openapi.json`
- Example responses for frontend development: `docs/mock/*.json`. **These contain illustrative values only, not real results.**
- Regenerate both after any schema change: `python scripts/export_openapi.py`
- Source of truth in code: `backend/app/schemas/contract.py`

## Conventions

| Topic | Rule |
|---|---|
| Format | JSON, UTF-8 |
| Dates | ISO `YYYY-MM-DD`. Timestamps are ISO 8601 with `Z` (UTC). |
| Money | Simulated USD, plain numbers (not strings) |
| Missing values | `null` (never an empty string) |
| Dataset selection | Every data endpoint accepts an optional `dataset_id`. If omitted, the most recently uploaded dataset is used. |
| CORS | The React dev server `http://localhost:5173` is allowed. Change with `CORS_ORIGINS`. |
| Safety | Recommendations are advisory. Savings are estimates. The API never changes cloud resources. |

## Endpoints

| Method and path | Purpose | Main inputs | Implemented in |
|---|---|---|---|
| GET `/health` | Is the API running? | none | Step 4 |
| POST `/datasets/upload` | Validate and register a billing CSV | multipart field `file` | Step 5 |
| GET `/cost/summary` | Totals, daily average, service breakdown, daily series | `dataset_id`, `start_date`, `end_date`, `service`, `region`, `environment` | Step 5 |
| GET `/forecast` | Actual vs predicted, metrics, model comparison | `dataset_id`, `model`, `horizon` | Steps 6 and 7 |
| GET `/anomalies` | Flagged days, threshold series, precision and recall | `dataset_id`, `method`, `service` | Step 8 |
| GET `/recommendations` | Advisory actions with evidence | `status` | Step 9 |
| POST `/recommendations/{recommendation_id}/review` | Record a human decision | JSON body: `reviewer`, `decision`, `notes` | Step 9 |

Until its step is built, an endpoint returns **HTTP 501** `{"detail": "Not implemented yet. Planned for Step N."}`. The frontend should show its "not available yet" state for 501 and use the mock files meanwhile.

## Allowed values

| Parameter | Values |
|---|---|
| `model` | `seasonal_naive`, `linear_regression`, `arima`, `lstm` (default `linear_regression`) |
| `horizon` | `1`, `7`, `30` days (default `1`) |
| `method` (anomalies) | `rolling_mean_3sd`, `median_mad` (default `rolling_mean_3sd`) |
| `status` / `review_status` | `pending`, `accepted`, `rejected`, `deferred` |
| review `decision` | `accepted`, `rejected`, `deferred` |
| recommendation `category` | `idle_resource`, `downsize`, `autoscaling`, `schedule_shutdown`, `unattached_storage`, `cost_anomaly` |

`service` filters use the names in the data (Compute, Storage, Database, Networking). For `/anomalies`, omitting `service` means the daily total.

## Errors

| Status | When | Body |
|---|---|---|
| 404 | `dataset_id` or recommendation not found | `{"detail": "..."}` |
| 413 | Uploaded file larger than `MAX_UPLOAD_MB` | `{"detail": "..."}` |
| 422 (upload) | The CSV failed validation | `{"detail": "...", "errors": ["..."], "warnings": ["..."]}` |
| 422 (other) | Invalid query value or request body (e.g. `horizon=5`) | FastAPI standard: `{"detail": [{"loc": [...], "msg": "...", "type": "..."}]}` |
| 501 | Endpoint not built yet | `{"detail": "Not implemented yet. Planned for Step N."}` |

## Screen-to-endpoint map (for the dashboard)

| Screen | Endpoints |
|---|---|
| Overview | `/cost/summary`, `/anomalies` (count), `/forecast` (model and MAE) |
| Upload | `/datasets/upload` |
| Cost explorer | `/cost/summary` with filters |
| Forecast | `/forecast` (`comparison` feeds the metric chart and table) |
| Anomalies | `/anomalies` (`series` for the chart with the threshold line, `events` for the table) |
| Recommendations | `/recommendations`, `/recommendations/{id}/review` |

## Rules for changing this contract

1. Changes after agreement must be **additive**: new optional fields or endpoints. Do not rename or remove fields.
2. Change the schema in `backend/app/schemas/contract.py` (with an example), run `pytest`, run `python scripts/export_openapi.py`, and tell the frontend developer.
3. Keep `docs/data_schema.md` (CSV format) and this file consistent.

## Open questions (to settle before the step that needs them)

| Question | Needed by |
|---|---|
| How is the resource inventory (CPU, hours running, attached) loaded for recommendations: a second upload endpoint, or loaded with the project? The plan lists a `resources` collection but no upload endpoint. | Step 9 |
| Is a "list datasets" endpoint needed for a dataset picker? Not in the plan; currently the latest dataset is used. | Step 5 |
| Whether anomaly events carry their own review status, or only recommendations do. The contract includes `review_status` on anomaly events (default `pending`) as in the report's API design. | Step 8 |

## Behaviour of the built endpoints (Step 5B)

**POST `/datasets/upload`** (multipart field `file`)
- Only `.csv` files. Size limit `MAX_UPLOAD_MB` (default 10): larger files return 413.
- The file is validated with the rules in `docs/data_schema.md` (required columns, ISO dates, numeric non-negative costs, no duplicate date+service rows, no missing days, at least 30 days). A rejected file returns 422 with `errors` (reasons) and `warnings`, and nothing is stored.
- Success returns 200 with `dataset_id` (`ds_0001`, `ds_0002`, ...), row count, day count, date range, services, `dataset_type` and any `warnings`.
- Only the base file name is kept (folders are removed).
- 503 if the database is not configured or cannot be reached.

**GET `/cost/summary`**
- `start_date` and `end_date` are inclusive and are clamped to the dataset's dates. A period completely outside the dataset, or `start_date` after `end_date`, returns 422.
- `service`, `region` and `environment` must be values that exist in the dataset (see `available_filters` in the response); otherwise 422 with the allowed values.
- `n_days` is the number of **calendar days** in the period. `daily_costs` has one entry per calendar day, with `0.0` where no row matched the filters. `daily_average_usd = total_cost_usd / n_days`.
- `service_breakdown` is sorted from the largest to the smallest cost; it is empty when the total is 0.
- `available_filters` lists the values for the Cost explorer dropdowns.
- Money values are rounded to 2 decimals.
- Region and environment are labels on each billing row (see `docs/data_schema.md`); they do not change the cost.