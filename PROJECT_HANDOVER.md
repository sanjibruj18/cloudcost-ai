# PROJECT_HANDOVER.md

**Project:** AI-Powered Cloud Cost Optimization & Forecasting Platform
**Group:** CSE/26/GROUP/02, Asansol Engineering College (Project No. CSE/26/PROJECT/31)
**Team:** Shankadeep Dey (Leader, 108001241023), Sanjib Ruj (108001241021), Isha Dutta (108001241010), Shivani Kumari Shaw (108001241025)
**Guide:** Pranabes Gangopadhyay
**Handover version:** 13 (after frontend step 6: Landing page built; Login and Register pages requested, forms-only version pending the user's decision; frontend follows the user's page plan `CloudCost_AI___Website_Pages_Plan.xlsx`; backend Steps 7C-9 paused at the user's request)
**Last updated:** 20 December 2026

> This document is the primary source of continuity. A new Claude conversation has NO access to earlier chats. Read all of it before doing anything. See also TASK_TRACKER.md.

---

## 0. Working rules from the user (follow strictly)

1. The **Development Plan PDF** (dated 16 Dec 2026) is the source of truth for scope, stack and the six-week timeline (17 Dec 2026 to 27 Jan 2027). Do not add features or change scope without discussing it first.
2. The user is a beginner on **Windows with PowerShell**. Give **one manageable step at a time**, with PowerShell commands, and wait for the user's output before the next step.
3. For every step provide: what we build; why; exact folder and file paths; complete working code; exact commands; how to test; expected successful output.
4. If an error occurs, resolve it before moving on. Do not rewrite working code unnecessarily.
5. Keep code modular so four members can work in parallel.
6. **Never claim a feature is implemented or tested unless the user has run it and shown output.** The final report must match what is really built.
7. After each step: progress summary (sections A to E), update PROJECT_HANDOVER.md and TASK_TRACKER.md with actual verification status. When the user says they are near their usage limit, regenerate this document immediately and give the copy-paste prompt.

**Lessons from Step 2 (apply going forward):**
- The user's VS Code was initially opened on the wrong folder and files landed in `E:\cloudcost-ai\` instead of `E:\cloudcost-ai\cloudcost-ai\`. Always start a step by reminding them: the project root is `E:\cloudcost-ai\cloudcost-ai`, open THAT folder in VS Code, save with Ctrl+S, and run commands from there. Ask for `Get-Location` output if something is "not found".
- Give a verification command that proves files are in the right place (e.g. `Get-ChildItem <folder> -Recurse -Include *.py`).

---

## 1. Project summary

A working web application (not just a UI prototype) that ingests cloud billing data (simulated or public; no live cloud account), forecasts costs, detects anomalies, and produces human-reviewed optimization recommendations on a React dashboard.

**Must have (plan section 3):** data upload and validation, MongoDB storage, FastAPI backend, React dashboard, seasonal-naive / Linear Regression / ARIMA / LSTM forecasts, anomaly detection, recommendations with human review.
**Should have:** Docker, GitHub Actions, AWS/Azure deployment, simple login, in-app anomaly alerts.
**Future scope (do not build):** live cloud billing APIs, multi-cloud, automatic resource changes, serverless cost control, carbon footprint.
**Drop first if behind:** login, Isolation Forest, cloud deployment. A reliable local Docker demo beats an unstable hosted one.
**"Real-time" detection** = detection that runs on every new upload (no live feed); the report must say so.
**Safety:** the platform never changes cloud resources; recommendations are advisory; savings are labelled estimates.

### Facts from the user's documents
- The report's original Python script and CSV were never shared. All code is written from scratch.
- The report's numbers are **unverified and will change**: Seasonal naive MAE 7.674 / RMSE 14.522 / MAPE 5.76%; Linear Regression 6.107 / 11.299 / 4.56%; ARIMA(2,1,2) 15.863 / 18.694 / 12.45%; 7 flagged days; 5 injected spikes. Never quote them; re-measure with our own code.
- Plan problems to fix: ARIMA in the report is a flat line (unfair comparison; evaluate all models on the same one-step-ahead task); 7 flags vs 5 spikes (store true labels, report precision/recall); no resource data; same region/environment for all services per day (fixed in Step 2).
- Split convention (from report and plan): drop first 7 days for lag features -> 723 usable days; 578 train (2024-01-08 to 2025-08-07), 145 test (2025-08-08 to 2025-12-30); take a validation slice from the end of training for tuning; keep the test set untouched. Features: day_index, day-of-week, month, lag_1, lag_7, rolling_7 (prior 7-day mean, no leakage).
- Anomaly rule to keep: day > previous 28-day mean + 3 std, min 14 days history. Compare median/MAD rule (the mean rule is inflated for 28 days after a big spike), run per service as well as total, optionally Isolation Forest; judge by precision, recall, false alerts.
- Recommendation rules (plan section 7, starting points): peak CPU < 5% for 14 days -> idle; p95 CPU < 30% -> downsize; large peak-vs-normal gap -> auto-scaling; non-production running all week -> schedule off-hours; unattached storage -> review/delete after backup; cost anomaly -> inspect usage and deployments. Each shows evidence, estimated saving, and status (pending/accepted/rejected/deferred).
- UI: dark navy "CloudCost" console, "Demo mode - synthetic billing data - USD" label; screens Overview, Upload, Cost explorer, Forecast, Anomalies, Recommendations; loading/empty/error states; laptop-projector friendly.
- Viva demo order: upload data, overview, compare forecasts, open flagged spike, review a recommendation, show saved decision. State what is simulated at the start.

### Open non-technical issues
- Course code mismatch: CS793 (top sheet) vs PROJ-CS781 (report): user to confirm with guide.
- Report: draft wording, unverified references [2] and [3] (first author of [1] is Sima Siami-Namini, initial S.), formula rendering and table overlap, signatures (guide and HOD Dr. Avishek Banerjee). Handled in the final report step.
- Check college rules on AI-assisted work; every member must be able to explain the code and report.

---

## A. Work completed

### Step 1: Environment setup. DONE (user confirmed; raw output not shared)
Repo `cloudcost-ai` (branch `main`, private GitHub repo shared with team), virtual environment, folder skeleton, dependencies, `scripts/init_structure.py`, `scripts/check_env.py`, `.gitignore`, `.env.example`, `requirements.txt`, `requirements-dev.txt`, `requirements.lock.txt`, `pytest.ini`, `README.md`.

### Step 2: Data generator. DONE (verified by the user on their machine)
Created:
- `data_generator/config.py` (paths, seed, dates, categories, column order)
- `data_generator/generate_billing.py` (daily service-level billing)
- `data_generator/generate_resources.py` (60 resources)
- `data_generator/generate_all.py` (one-command entry point; `run()` function reused by tests)
- `data_generator/tests/__init__.py`, `data_generator/tests/test_generator.py` (18 tests)
- `docs/data_schema.md` (the data contract)
Modified: `pytest.ini` (testpaths now `backend/tests ml/tests data_generator/tests`).
Generated: `data/raw/synthetic_cloud_billing_dataset.csv`, `data/raw/synthetic_cloud_resources.csv` (both gitignored, regenerate any time); `data/sample/billing_sample.csv` (first 90 days, 360 rows) and `data/sample/resources_sample.csv` (all 60 rows), committed for tests.

Implementation decisions (important):
- Seed 20261213 for billing (`np.random.default_rng(seed)`); resources use `seed + 1`.
- Billing cost per service per day = base x (1 + trend x day_index) x weekly[dow] x (1 + annual_amp x sin(2 pi x dayofyear/365.25 + phase)) x (1 + N(0, noise)). Per-service parameters live in `SERVICE_PARAMS` in `generate_billing.py` (Compute base 55, Storage 22 with the fastest growth, Database 22, Networking 9). `usage_units = cost / unit_price x (1 + N(0, 0.03))`.
- 10 injected spikes: multiplier uniform 1.8 to 3.2 on one service-day; plan Compute 3, Database 3, Storage 2, Networking 2; 7 in train period (day index 45 to 584) and 3 in test period (index 585 to 729); at least 30 days apart; none in the first 45 days. Flag stored as `is_injected_anomaly`.
- Region/environment on billing rows are randomly drawn labels with no effect on cost (documented limitation); the resource dataset carries meaningful region/environment.
- Resource profiles: healthy 38 (Compute 16, Database 6, Storage 11, Networking 5), idle 5 (Compute 4, Database 1), oversized 8 (Compute 5, Database 3), spiky_load 3, offhours 2, unattached_storage 4. CPU columns are empty (NaN) for Storage and Networking. Non-production Compute/Database resources are scheduled 40-60 h/week except the planted `offhours` ones (168 h). `planted_issue` is ground truth for testing; the recommendation engine must never read it.
- Rule separation guaranteed by construction and by tests: idle peak < 5; oversized p95 < 30 and peak >= 5; spiky gap (peak - avg) >= 55 and p95 >= 30; normal resources p95 >= 30, peak >= 5, gap < 50.

### Step 3A: Preprocessing library. DONE (verified by the user)
Created:
- `ml/preprocessing/validation.py`: `validate_billing(df) -> ValidationReport` (errors, warnings, stats; `.is_valid`, `.to_dict()`), `clean_billing(df)`, `load_billing(source) -> (clean_df, report)` (raises `BillingValidationError` carrying `.report`; accepts a path or a file-like object, so the upload endpoint can reuse it).
- `ml/preprocessing/aggregation.py`: `daily_total(billing)` -> [date, cost_usd]; `daily_by_service(billing, value="cost_usd")` -> wide table (index date, one column per service); `daily_anomaly_flags(billing)` (evaluation only; needs `is_injected_anomaly`).
- `ml/preprocessing/features.py`: `make_features(daily)` and `FEATURE_COLUMNS = [day_index, day_of_week, month, lag_1, lag_7, rolling_7]`.
- `ml/preprocessing/split.py`: `chronological_split(features, test_fraction=0.2, validation_fraction=0.15) -> SplitResult(train, fit, validation, test)`.
- `ml/tests/test_preprocessing.py` (41 tests), `scripts/preview_preprocessing.py`.
Modified: `data_generator/generate_billing.py` and `data_generator/tests/test_generator.py` (pandas `dayofweek`/`dayofyear` replaced by `day_of_week`/`day_of_year`; the warnings are gone; generated data unchanged).

Validation rules (the upload contract):
- Required columns: date, service, usage_units, cost_usd, region, environment. Optional: dataset_type, is_injected_anomaly (extra columns are dropped by `clean_billing`).
- ERRORS (file rejected): no rows; missing required column; invalid/missing date (ISO YYYY-MM-DD); missing, non-numeric, infinite or negative cost_usd/usage_units; blank service/region/environment; non-boolean `is_injected_anomaly`; duplicate (date, service) rows; any missing calendar day between min and max date; fewer than 30 days (`MIN_DAYS`).
- WARNINGS (file accepted): zero-cost rows (MAPE unreliable, use WAPE); a service present on fewer days than the others.
- Error messages list spreadsheet-style row numbers (header = row 1) and up to 5 examples.

Design decisions:
- Missing days are an ERROR, not auto-filled: forecasting needs a continuous daily series; interpolation would alter the data silently. (Documented limitation for real data with gaps.)
- `day_index` counts from the first day of the input series (0-based) and is kept after dropping the first 7 rows, so the first usable row (2024-01-08) has `day_index = 7`.
- `rolling_7` = mean of the previous 7 days (`shift(1).rolling(7)`); the current day is never included. A leakage test proves features of day t never change when the cost of a later day changes.
- Split sizes use rounding: n=723 -> test = round(723x0.2) = 145, train = 578; validation = round(578x0.15) = 87 taken from the END of train, so fit = 491. Workflow: tune on fit -> validation; refit the chosen model on train; score on test once.

### Step 3B: Exploratory analysis. DONE (verified by the user)
Created: `ml/analysis/__init__.py`, `ml/analysis/stats.py` (weekday_profile, monthly_profile, service_summary, adf_test, stationarity_table), `ml/analysis/plots.py` (6 matplotlib figures; backend forced to `Agg`), `ml/analysis/eda.py` (`run_eda(billing, out_dir)`), `scripts/run_eda.py`, `ml/tests/test_analysis.py` (7 tests). Output in `docs/figures/`: `daily_cost_trend.png`, `cost_by_service.png`, `service_trends.png`, `weekday_pattern.png`, `monthly_pattern.png`, `acf_pacf_train_diff.png`, `eda_summary.md`.
Verified results (user's machine): `pytest -q` 66 passed (16.4 s). `run_eda.py` output: service totals Compute 45218.77 (49.12%), Storage 21359.84 (23.20%), Database 17817.27 (19.35%), Networking 7668.14 (8.33%); growth first 60 vs last 60 days: Compute 22.67%, Storage 57.65%, Database 18.98%, Networking 38.03%. Weekday ratio to overall mean: Mon 1.052, Tue 1.061, Wed 1.051, Thu 1.055, Fri 1.030, Sat 0.883, Sun 0.866. ADF on the training period (2024-01-08 to 2025-08-07, 578 days): level stat -0.9330, p = 0.7769 (not stationary); first difference p < 0.0001 (stationary); lag-7 seasonal difference p < 0.0001; first + seasonal difference p < 0.0001. Conclusion used for modelling: ARIMA d = 1 is justified; a 7-day season is worth trying in SARIMA.
Observations to remember: two injected spikes (Networking 2024-09-22 and Database 2025-08-31) are barely visible in the daily TOTAL chart but clear in the per-service chart, which is the evidence for per-service anomaly detection (Step 8). The monthly pattern mixes seasonality with the growth trend, so do not present it as pure seasonality in the report.

### Step 4: FastAPI skeleton and API contract. DONE (verified by the user)
Created: `backend/app/core/config.py` (`Settings` from environment/.env: app_name, app_version 0.1.0, app_env, cors_origins, mongodb_uri, mongodb_db_name=cloudcost, max_upload_mb=10; `get_settings()`), `backend/app/schemas/contract.py` (all request/response models with tested examples, `EXAMPLE_MODELS`, `first_example`), `backend/app/api/health.py` (GET /health), `backend/app/api/routes.py` (the 6 contract endpoints; all return HTTP 501 "Not implemented yet. Planned for Step N." until built), `backend/app/main.py` (`create_app(settings)`, CORS for http://localhost:5173 and http://127.0.0.1:5173, `app = create_app()`), `backend/tests/test_api.py` (37 tests), `scripts/export_openapi.py` (writes `docs/openapi.json` and 9 files in `docs/mock/`), `docs/api_contract.md`. Modified: `.env.example` (adds APP_ENV, CORS_ORIGINS), `requirements-dev.txt` (adds `httpx2>=2.0`; recent Starlette prefers it for TestClient).
Verified results (user's machine): `pytest -q` 103 passed; `export_openapi.py` wrote `docs\openapi.json` and 9 mock files; uvicorn started on port 8000; `GET /health` returned status ok / app CloudCost API / version 0.1.0 / environment development; `GET /forecast?horizon=7` returned 501; `GET /forecast?horizon=5` returned 422; `/docs` and `/openapi.json` returned 200.
Contract summary (v0.1; additive changes only): GET /health; POST /datasets/upload (Step 5B); GET /cost/summary (Step 5B); GET /forecast `model` in {seasonal_naive, linear_regression, arima, lstm}, `horizon` in {1, 7, 30}; GET /anomalies `method` in {rolling_mean_3sd, median_mad}, optional `service`; GET /recommendations optional `status`; POST /recommendations/{id}/review body {reviewer, decision in {accepted, rejected, deferred}, notes}. Review statuses: pending, accepted, rejected, deferred. Every data endpoint takes an optional `dataset_id` (default: latest uploaded dataset). Open questions are listed at the end of `docs/api_contract.md` (resource inventory upload, dataset listing endpoint, anomaly review status).

### Step 6: Seasonal-naive and Linear Regression with a fair evaluation. DONE (verified by the user)
Created: `ml/forecasting/metrics.py` (mae, rmse, mape -> None if any actual is 0, wape -> None if actuals sum to 0, `compute_metrics`), `ml/forecasting/models.py` (`SeasonalNaive` = lag_7; `LinearRegressionForecaster(calendar_encoding="numeric"|"onehot")` on the six plan features, one-hot = weekday indicators with Monday as reference + month indicators with January as reference; `candidate_models()`; all models: `fit(train_with_target)`, `predict(features_without_target)`), `ml/forecasting/evaluate.py` (`evaluate_models(features, models, split=None)`: fit on `fit` -> validation metrics; refit on `train` -> test metrics scored once; `EvaluationResult.metrics_table/improvement_vs/best_on_validation`), `ml/forecasting/reporting.py` (figures, `metrics_excluding_dates`, `write_results_markdown`), `scripts/run_forecast_eval.py`, `ml/tests/test_forecasting.py` (25 tests; includes protocol tests with a spy model: models are fitted on 491 then 578 rows, never receive the target column when predicting, and learn only from data before the period they predict).
Verified results (user's machine): `pytest -q` 178 passed. Split: fit 491, validation 87 (2025-05-13 to 2025-08-07), train 578, test 145 (2025-08-08 to 2025-12-30). VALIDATION MAE / RMSE: seasonal_naive 5.293 / 10.465; linear_regression_numeric 5.245 / 8.757; linear_regression_onehot 3.814 / 7.957 (one-hot chosen on validation). TEST MAE / RMSE / MAPE% / WAPE%: seasonal_naive 6.893 / 14.913 / 4.744 / 4.889; linear_regression_numeric 6.657 / 12.097 / 4.518 / 4.722; linear_regression_onehot 5.627 / 11.303 / 3.744 / 3.991. Test MAE improvement over the baseline: numeric 3.4%, one-hot 18.4%. Without the 3 injected-spike days in the test period (142 days) MAE: 5.728 / 5.570 / 4.473. Outputs in `docs/figures/`: `forecast_test_predictions.png`, `forecast_mae_comparison.png`, `forecast_results.md`.
Findings for the report: the numeric weekday/month encoding barely helps because weekday is not a straight line; the seasonal-naive forecast repeats each spike one week later (echo), doubling its error; injected spikes hurt every model and are the job of anomaly detection. The old report's figures (MAE 7.674 / 6.107 / 15.863) do NOT reproduce on the regenerated data and must not be quoted. Results are for synthetic data only.

### Step 5B: Upload endpoint and cost summary. DONE (verified by the user against real Atlas)
Created: `backend/app/api/deps.py` (`get_db`: connects on first use, creates indexes, HTTP 503 if MONGODB_URI is missing; connection errors become 503 via the handler in main.py), `backend/app/services/cost.py` (`build_cost_summary`, `InvalidRequest`), `backend/tests/test_upload_and_cost.py`. Modified: `backend/app/api/routes.py` (real `POST /datasets/upload` and `GET /cost/summary`; forecast, anomalies, recommendations and review still return 501), `backend/app/main.py` (lifespan closes the Mongo client; `PyMongoError` -> 503 "The database is unavailable or returned an error"), `backend/app/schemas/contract.py` (new `AvailableFilters`; optional `available_filters` on `CostSummaryResponse`), `backend/tests/test_api.py` (those two endpoints are no longer 501; `get_db` is overridden with an in-memory fake), `docs/api_contract.md` (section "Behaviour of the built endpoints"), `docs/openapi.json`, `docs/mock/cost_summary.json`.
Behaviour: upload accepts only `.csv` (else 422 body {detail, errors, warnings}), limit MAX_UPLOAD_MB (413), validates with `ml.preprocessing.validation.load_billing` (422 with reasons, nothing stored), keeps only the base file name, returns 200 with dataset_id (ds_0001...), row_count, n_days, date range, services, dataset_type, warnings, validation_status. Cost summary: period clamped to the dataset; `n_days` = CALENDAR days in the period; `daily_costs` has one entry per calendar day (0.0 where nothing matched); `daily_average_usd = total / n_days`; breakdown sorted by cost; region/environment/service must exist in the dataset (422 lists the allowed values); no dataset -> 404; money rounded to 2 decimals. Dependency note: FastAPI resolves `get_db` before validating the request, so a missing database gives 503 even for an invalid request.
Verified results (user's machine, real Atlas): `pytest -q` 153 passed; `export_openapi.py` wrote 10 files; uvicorn log shows POST /datasets/upload 200 (the real 2,920-row file; dataset ds_0001), GET /cost/summary 200; `GET /cost/summary` returned dataset_id ds_0001, 2024-01-01 to 2025-12-30, n_days 730, total_cost_usd 92064.02, daily_average_usd 126.12; service breakdown Compute 45218.77 (49.12%), Storage 21359.84 (23.2%), Database 17817.27 (19.35%), Networking 7668.14 (8.33%); Compute for 2024-02-01..2024-02-29: n_days 29, total 1701.08; `service=Quantum` -> 422; uploading README.md -> 422 "Only .csv files are accepted". Commits `7e3a87d` (code) and `b664192` (documents) are pushed to origin/main.
The Atlas database `cloudcost` now holds one real dataset: `ds_0001` (2,920 billing records). UPDATE 20 Dec 2026: the user uploaded the same file again through the new Upload screen (ds_0002), and a third time during the Overview test (ds_0003, seen in a screen recording). Atlas now holds THREE identical datasets, `ds_0001`, `ds_0002`, `ds_0003` (2,920 rows each). `GET /cost/summary` without `dataset_id` uses the newest (`ds_0003`) and shows the same numbers (730 days, total 92064.02, average 126.12). There is no delete endpoint, so the duplicates stay (the plan's Datasets page, with switch and delete, would need a new backend endpoint). Do not upload again without a reason: each upload becomes the new "latest" dataset.

### Step 5A: MongoDB connection and storage layer. DONE (verified by the user against real Atlas)
The user must first create a free MongoDB Atlas cluster (M0), a database user, allow their IP in Network Access, copy the connection string and put it in a local `.env` (never committed, never shared in chat). Created by the assistant: `backend/app/db/mongo.py` (`create_client`, `get_database`, `ping`, `ensure_indexes`, collection names; uses `certifi` for `mongodb+srv://`; raises `DatabaseNotConfigured` if MONGODB_URI is empty or still the placeholder), `backend/app/db/repository.py` (`next_dataset_id` -> ds_0001, ds_0002 via a counters collection; `save_dataset` with rollback on failure; `get_dataset`, `get_latest_dataset`, `resolve_dataset`, `load_billing_df`, `delete_dataset`; `DatasetNotFound`), `scripts/check_db.py` (connects, creates indexes, saves the 90-day sample under temporary id `ds_dbcheck`, reads it back, compares, deletes it; never prints the connection string), `backend/tests/test_repository.py` (16 tests using `mongomock`). Modified: `config.py` (adds `mongodb_timeout_ms=5000`), `requirements.txt` (adds `certifi`), `requirements-dev.txt` (adds `mongomock`).
Database design: collections `datasets` (dataset_id, filename, uploaded_at, row_count, n_days, date_min, date_max as ISO strings, services, dataset_type, warnings), `billing_records` (one document per dataset_id + date + service with usage_units, cost_usd, region, environment, optional dataset_type and is_injected_anomaly; `date` stored as a BSON date at midnight), `counters`. Indexes: `datasets.dataset_id` unique; `datasets.uploaded_at` descending; `billing_records (dataset_id, date, service)` unique (name `dataset_date_service_unique`). Collections `resources`, `forecast_runs`, `anomaly_events`, `recommendations`, `reviews` are NOT created yet.
Verified results (user's machine, real Atlas M0 cluster, database name `cloudcost`): `pytest -q` 119 passed (103 + 16 new); `python scripts/check_db.py` printed: connected (server version 8.0.40-patch-1d3ae863dea), indexes created, saved 360 rows / 90 days / 2024-01-01 to 2024-03-30, rows match True, cost total matches True, dates match True, 0 leftover check documents, `DATABASE CHECK PASSED.` The commit (3f7092f) was pushed; `.env` was not committed. The Atlas cluster, database user and IP access list exist and the `.env` file with MONGODB_URI exists on the user's machine only.
Note: mongomock checks unique indexes very slowly for big inserts (about 8 s for 2,920 rows; real MongoDB is fast), so the full-size repository tests use a fake database without the unique index and the index/rollback tests use a 100-day dataset.

### Step 7A: ARIMA / SARIMA on the same one-day-ahead task. DONE (verified by the user)
Created by the assistant: `ml/forecasting/arima.py` (`SarimaForecaster(order, seasonal_order, name)`: statsmodels SARIMAX fitted on the training target only; `predict(features)` appends the ACTUAL costs of earlier days (taken from the `lag_1` column) with `refit=False` and returns one-step-ahead predictions; it checks that the rows to predict directly follow the training period; fit warnings are captured in `fit_warnings`, not printed; `summary_row()` gives order, seasonal order, AIC, converged flag, warning count; `candidate_arima_models()` = arima_212 (the report's configuration), sarima_011_011_7, sarima_111_011_7, sarima_111_111_7, sarima_212_111_7), `ml/forecasting/comparison.py` (`write_comparison_markdown`), `scripts/run_arima_eval.py` (all models on one test set; writes `docs/figures/arima_test_predictions.png`, `model_mae_comparison.png`, `arima_results.md`), `ml/tests/test_arima.py` (16 tests incl. causality test: changing the actual cost of day k-1 changes predictions only from day k onward).
Verified results (user's machine, 20 Dec 2026): `pytest -q` 194 passed in 21.36 s; `python scripts/run_arima_eval.py` printed exactly the numbers below (every figure of the earlier sandbox reference matched). VALIDATION MAE: seasonal_naive 5.293, linear_regression 3.814, arima_212 8.070, sarima_011_011_7 3.948, sarima_111_011_7 3.950, sarima_111_111_7 3.990, sarima_212_111_7 3.999. ARIMA family chosen on validation: sarima_011_011_7; best overall on validation: linear_regression. TEST MAE / RMSE / MAPE%: seasonal_naive 6.893 / 14.913 / 4.744; linear_regression 5.627 / 11.303 / 3.744; arima_212 10.246 / 14.778 / 7.255 (-48.6% vs baseline); sarima_011_011_7 5.127 / 10.998 / 3.421 (+25.6%); sarima_111_011_7 5.166; sarima_111_111_7 5.192; sarima_212_111_7 5.279 (RMSE may differ in the last digit across statsmodels versions). Final-fit AIC on train: arima_212 4347.8 (1 fit warning: non-invertible starting MA parameters), sarima_011_011_7 3813.8, sarima_111_011_7 3815.3, sarima_111_111_7 3816.9, sarima_212_111_7 3819.0. Without spike days (142 days) MAE: naive 5.728, LR 4.473, arima_212 9.317, sarima_011_011_7 3.954. TEST RMSE: seasonal_naive 14.913, linear_regression 11.303, arima_212 14.778, sarima_011_011_7 10.998, sarima_111_011_7 11.036, sarima_111_111_7 11.040, sarima_212_111_7 11.075. TEST MAPE%: sarima_011_011_7 3.421, sarima_111_011_7 3.452, sarima_111_111_7 3.471, sarima_212_111_7 3.523, arima_212 7.255. All five final fits converged; only arima_212 had a fit warning (1). Files written: `docs/figures/arima_test_predictions.png`, `model_mae_comparison.png`, `arima_results.md`. The code was committed and pushed as `cacb87a`. The user has not yet described the PNG figures, so they are not visually inspected by the assistant.
Findings: the report's non-seasonal ARIMA(2,1,2) is the worst model even under a fair evaluation because it has no weekly seasonality; the seasonal variants (7-day season) are the best models on test. Linear Regression is best on validation but SARIMA is better on test; the validation gap is small (3.814 vs 3.948), so ONE split cannot settle the final choice. DECISION: the final model is chosen after rolling-origin backtesting (Step 7C) and the LSTM result (7B), using validation/backtest scores only, never by picking the best test score. Remaining 7B (LSTM), 7C (7- and 30-day horizons + rolling-origin backtesting), 7D (wire `GET /forecast` and store forecast runs in MongoDB).

### Step 7B: LSTM on the same one-day-ahead task. DONE (verified by the user)
Created: `ml/forecasting/lstm.py` (`LstmForecaster(window=14, units, name, seed=42, max_epochs=200, patience=15, validation_fraction=0.15, batch_size=32)` and `candidate_lstm_models()` = `lstm_16`, `lstm_32`), `ml/tests/test_lstm.py` (15 tests), `scripts/run_lstm_eval.py`. Same `fit(train with target)` / `predict(features without target)` interface. Inputs: the 14 previous daily costs scaled with the training mean and standard deviation only, plus one-hot weekday (6 columns) and month (11 columns) of the day being predicted. Network: one LSTM layer, concatenated with the calendar columns, Dense(8, relu), Dense(1); Adam (learning rate 0.005), loss MAE. Early stopping: inside `fit` the LAST 15% of the training samples are held back and training stops when their error stops improving (patience 15, best weights restored); the test period is never seen. `predict` refuses rows that do not directly follow the training period (same check as SARIMA) and builds each 14-day window from the stored training tail plus the `lag_1` values, so the cost of the day being predicted is never read. Repeatability: fixed seed, TensorFlow deterministic ops, oneDNN switched off in code (`TF_ENABLE_ONEDNN_OPTS=0`). TensorFlow 2.22.0 (Keras 3.16.0) was installed and added to `requirements.txt` (`tensorflow>=2.16`) and `requirements.lock.txt` (commit 61f87e9).
Verified results (user's machine, 20 Dec 2026): `pytest ml\tests\test_lstm.py -q` 15 passed in 78.43 s; `pytest -q` 209 passed in 54.17 s. `python scripts/run_lstm_eval.py` was run twice and the saved console output of the two runs was identical (`Compare-Object` printed nothing), so the results are repeatable. The seasonal_naive, linear_regression and sarima_011_011_7 rows were identical to Step 7A.
VALIDATION MAE / RMSE: seasonal_naive 5.293 / 10.465, linear_regression 3.814 / 7.957, sarima_011_011_7 3.948 / 7.973, lstm_16 4.750 / 8.608, lstm_32 5.570 / 9.245. LSTM size chosen on validation: lstm_16. Best model overall on validation: linear_regression.
TEST MAE / RMSE / MAPE% / WAPE% (145 days, 2025-08-08 to 2025-12-30): seasonal_naive 6.893 / 14.913 / 4.744 / 4.889; linear_regression 5.627 / 11.303 / 3.744 / 3.991; sarima_011_011_7 5.127 / 10.998 / 3.421 / 3.637; lstm_16 9.195 / 14.716 / 6.088 / 6.522; lstm_32 9.509 / 15.232 / 6.311 / 6.745. MAE change vs seasonal_naive: LR +18.4%, SARIMA +25.6%, lstm_16 -33.4%, lstm_32 -37.9%.
Without the 3 spike days (142 days) MAE / RMSE: seasonal_naive 5.728 / 11.152, linear_regression 4.473 / 5.504, sarima_011_011_7 3.954 / 4.801, lstm_16 8.054 / 10.385, lstm_32 8.364 / 10.964.
LSTM training (final fit on train): lstm_16 22 epochs run, best epoch 7, hold-out MAE 4.59 USD; lstm_32 39 epochs, best epoch 24, hold-out MAE 4.06 USD.
Findings: on this synthetic series the LSTM is clearly worse than Linear Regression and SARIMA, on validation AND on test, and worse than the seasonal-naive baseline on test. This is reported as it is (the plan says LSTM may underperform regression). It applies to this one setup (window 14, two sizes, little tuning, 578 training rows) and is not proof that no LSTM could do better. The final model is still decided after rolling-origin backtesting (7C); currently SARIMA (best on test) and Linear Regression (best on validation) are the candidates. Files written: `docs/figures/lstm_test_predictions.png`, `lstm_results.md`; `model_mae_comparison.png` was overwritten with a version that includes the LSTMs. The PNG figures have not been described to the assistant, so they are not visually reviewed. Console shows harmless TensorFlow messages on stderr (deprecated `reset_default_graph` warning, `use_unbounded_threadpool` NodeDef messages).

### Frontend part 1 (Step 10, started early at the user's request): IN PROGRESS
Scope (proposed by the assistant, not objected to by the user): app shell, Upload, Overview and Cost explorer for the endpoints that exist (`GET /health`, `POST /datasets/upload`, `GET /cost/summary`); Forecast, Anomalies and Recommendations are honest "not available yet" placeholders (no data shown) because those endpoints return 501. Done so far: shell, Upload, shared state components, Overview. NOT built yet: Cost explorer; the Upload upgrade required by the page plan.
Setup (user's machine): Node v25.5.0 (a "Current", non-LTS release; Vite needs 20.19+ or 22.12+), npm 11.8.0. `npm create vite@latest frontend -- --template react` (create-vite 9.4.1; plain JavaScript). Choices: linter Oxlint, Vite DevTools No, "install and start now" No. `npm install` and `npm install recharts` inside `frontend\`. Mistake made once: the npm commands were first run in the repo root and created a stray `package.json`, `package-lock.json` and `node_modules` there; the user deleted exactly those three and `git status` then showed only the new `frontend/` folder. Packages (`frontend/package.json`): react ^19.3.1, react-dom ^19.3.1, recharts ^3.11.3; dev: vite ^8.4.3 (running 8.4.4), @vitejs/plugin-react ^6.3.1, oxlint ^1.97.0. `node_modules` and `dist` are git-ignored (checked with `git check-ignore`).
Files created: `frontend/index.html`, `frontend/src/{main.jsx, App.jsx, index.css, screens.js}`, `frontend/src/api/client.js`, `frontend/src/screens/{Placeholder.jsx, Upload.jsx}`. Unused template leftovers: `frontend/src/assets/{hero.png, react.svg, vite.svg}`, `frontend/public/icons.svg` (harmless, can be deleted later).
Design: dark navy theme (CSS variables in `index.css`); sidebar with the six screens from `screens.js` (`ready` flag per screen); top bar with the "Demo mode · synthetic billing data · USD" pill and a Backend online/offline pill driven by `GET /health` every 15 s (never throws, so the app works with the backend off); `App.jsx` shows a real screen if it is listed in `BUILT_SCREENS` (currently only `upload`), otherwise `Placeholder.jsx`. `api/client.js` is the ONLY file that talks to the backend: base URL `http://localhost:8000` (override with `VITE_API_URL`), `ApiError` (status 0 = backend unreachable; carries `errors` and `warnings` from a 422), `getHealth`, `getCostSummary(filters)`, `uploadDataset(file)`. No browser storage is used. Upload screen: file chooser (`.csv`), button disabled until a file is chosen and during upload, client-side `.csv` name check, green box with dataset id / file name / rows / days / date range / services / type / warnings on success, red box on errors (titles for status 0, 413, 422, 503), file selection cleared after a success.
Commits (pushed): `811f0d2` (project, shell, API client, placeholders), `2b5a82e` (Upload screen). Commands: `cd frontend`, `npm install`, `npm run dev` (http://localhost:5173), `npm run lint`, `npm run build`. Backend for testing (separate terminal, venv active): `uvicorn backend.app.main:app --reload --port 8000`. LF/CRLF warnings from `git add` are harmless.
Verified by the user (screenshots and output shown): `npm run lint` 0 warnings and 0 errors (7 files); `npm run build` succeeded (20 modules); dev server started on port 5173; shell screenshot (backend OFF): dark navy theme, sidebar with six items, yellow demo pill, red "Backend offline" pill, Overview highlighted with the blue "Backend ready" tag. With the backend running: `GET /health` returned ok (CloudCost API 0.1.0), the pill was green "Backend online"; uploading `data/raw/synthetic_cloud_billing_dataset.csv` showed the green box (ds_0002, 2,920 rows, 730 days, 2024-01-01 to 2025-12-30, services Compute / Database / Networking / Storage, synthetic_simulation, no warnings); uploading a deliberately broken CSV (`E:\cloudcost-ai\bad_upload_test.csv`, outside the repo) showed the red "The file was rejected" box with "The file failed validation." and "Missing required column(s): cost_usd, region, environment."; afterwards `GET /cost/summary` returned `ds_0002`, 730 days, total 92064.02, average 126.12 (so the rejected file stored nothing).
NOT verified yet (do not claim): clicking through every menu item (only Overview was seen); the non-CSV check (choosing `README.md` should show "Only .csv files can be uploaded."); the "Cannot reach the backend" upload error box with the backend off (only the red pill was seen); the `POST /datasets/upload` 200/422 lines of the uvicorn log (not pasted); the 413 and 503 error boxes. There are no automated frontend tests (planned for Step 11).
UNEXPLAINED incident: at the start of the test session `GET /cost/summary` returned HTTP 503 `{"detail":"The database is unavailable or returned an error. Check the connection."}` while `/health` was ok (it does not touch the database); some minutes later the upload and cost summary worked. The user has not said what changed, and `scripts/check_db.py` was not run. A likely but UNCONFIRMED cause is the Atlas IP access list (a changed public IP address). Risk for the viva demo on another network: allow that network's IP in Atlas (Network Access) beforehand.

Frontend page plan (supplied by the user, 20 Dec 2026): `CloudCost_AI___Website_Pages_Plan.xlsx` (sheets Pages, Build order, Dropdown options): 39 pages in 5 phases (1 Core dashboard: shared layout with loading/empty/error states, Overview, Upload, Cost Explorer, Empty state; 2 ML screens: Forecast, Anomalies, Recommendations, after backend Steps 7D, 8, 9; 3 Login and plans: Login, Company Registration, Pricing, Home, simulated Payment; 4 Billing and extras: Subscription, Billing History, Datasets, Resource Inventory, Review History, Alerts, Help, system pages; 5 Optional: public extras, Team Members, Admin, Reports and the rest). Phases 1 and 2 are the six screens of the approved Development Plan. PHASES 3 TO 5 GO BEYOND THE APPROVED PLAN (login, company registration, plans, simulated payments, roles, admin; they need new backend endpoints such as /auth, /billing, /company, admin, plus new MongoDB collections). Do NOT start any page that needs new backend work or accounts/payments without the user's explicit confirmation at that point. The user's deadline is not known (asked, not answered). The user chose to work on the frontend before the backend; the assistant advised that this is safe for Phase 1 (finished endpoints only), that Phase 2 screens should wait for the real backend responses, and that Phases 3 to 5 compete for time with backend Steps 7C to 9.
Frontend step 4 (shared states): `src/components/StateViews.jsx` (`LoadingState`, `ErrorState(error, onRetry)`, `EmptyState(onAction)`), `src/hooks/useCostSummary.js` (phases loading | ready | empty | error; HTTP 404 without a dataset_id counts as empty; `reload()`), spinner and `.btn-small` styles. Reading the backend code showed: `repository.get_latest_dataset` raises `DatasetNotFound("No dataset has been uploaded yet.")`, a named missing dataset gives `Dataset 'ds_xxxx' not found.`; the mapping of this error to HTTP 404 was NOT seen in the code and is NOT verified. `backend/app/api/deps.py` connects to MongoDB lazily on the first request that needs the database (`/health` never touches it) and does not keep a failed connection, so the next request retries (consistent with a temporary connection problem; the actual cause of the earlier 503 is still unknown). Lint and build passed (user's output); the commit of this step was NOT confirmed to the assistant (later `git status` no longer listed `components/` and `hooks/`, so it was probably committed; check `git log`).
Frontend step 5 (Overview): `src/format.js`, `src/screens/Overview.jsx`, `App.jsx` (`BUILT_SCREENS` now has overview and upload; `goTo` prop lets the empty state jump to Upload), Overview styles in `index.css`. Content per the plan: KPI cards (total cost, daily average, top service, and "Not available yet" cards for anomalies and forecast error), Recharts line chart of `daily_costs`, service breakdown bars, a "Latest anomaly alerts" panel that says "Not available yet" (no invented numbers), loading/empty/error states with a Try again button. Verified by the user: `npm run lint` 0 warnings and 0 errors (11 files); `npm run build` succeeded (622 modules; one JS file of 641 kB triggers Vite's "chunk larger than 500 kB" warning, harmless for a local demo, revisit at deployment); `git status` showed exactly the expected 4 files. Seen in the user's screen recording (assistant extracted frames): with the backend online the Overview shows the spinner, then dataset `ds_0002`, 2024-01-01 to 2025-12-30, 730 days, Total cost $92,064.02, Daily average $126.12, Top service Compute $45,218.77 (49.1%), two yellow "Not available yet" cards, a blue daily-cost line chart with working tooltips (for example 2025-05-18 $115.18, 2025-11-22 $223.99) and visible spikes, service bars (Compute, Storage, Database, Networking), the alerts panel with its "Not available yet" tag. After another upload the Overview showed `ds_0003` with the same numbers. The PowerShell output `(Invoke-RestMethod .../cost/summary).service_breakdown` gave Compute 45218.77 (49.12), Storage 21359.84 (23.2), Database 17817.27 (19.35), Networking 7668.14 (8.33), which matches the bars and sums to 92064.02. The recording also showed the Upload screen disabling the chooser and button with "Uploading..." and then the green success box for ds_0003. Cosmetic: the five KPI cards wrap (4 + 1) at the recorded window width.
NOT verified at the time of step 5 (the Overview offline box was seen later, see step 6; the 404 status is still unconfirmed): the Overview offline state (red "Cannot reach the backend" box and Try again), the HTTP 404 behaviour (the user's `Invoke-RestMethod ...?dataset_id=ds_9999` failed with "Unable to connect" because the backend was not running at that moment), the empty state on screen, the Upload non-CSV check and offline box, the uvicorn log lines, the 413 and 503 boxes. No automated frontend tests (Step 11).

Frontend step 6 (Landing page, Phase 3 of the page plan): the user asked for "a log in page, register page, and landing page". The assistant took this as the user's go-ahead for these three PAGES only, NOT for any backend account system (none exists). Files: `src/hooks/useView.js` (the shown view is kept in the URL hash: #landing, #login, #register, #app; reload and Back work; no hash = landing), `src/Dashboard.jsx` (the former App.jsx content plus a "← Home" button), `src/App.jsx` (now only chooses the view), `src/screens/Landing.jsx` (headline, description, "Demo mode" note, buttons Open the demo dashboard / Create an account / Log in / Sign up, six feature cards labelled "Available in the demo" (Upload and validate, Cost overview) or "In development" (Cost explorer, forecasting, anomaly detection, recommendations); no invented statistics, no pricing), `src/screens/AccountPlaceholder.jsx` (Log in and Create a company account pages that say "Not built yet" because the backend has no account system), landing styles in `index.css`.
Verified by the user: `npm run lint` 0 warnings and 0 errors (15 files); `npm run build` ok (626 modules, 646 kB JS, same chunk-size warning); `git status` listed exactly the six expected files; the query `GET /cost/summary?dataset_id=ds_9999` returned the message `Dataset 'ds_9999' not found.` but PowerShell did not show the status code, so the 404 mapping is still unconfirmed (to see it: `try { Invoke-RestMethod "http://localhost:8000/cost/summary?dataset_id=ds_9999" } catch { $_.Exception.Response.StatusCode.value__ }`). Seen in the user's screen recording (assistant extracted frames): the landing page at `#landing` with the headline, description, "Open the demo dashboard" and "Create an account" buttons, the yellow demo note, and "Log in" / "Sign up" in the top bar; "Open the demo dashboard" went to `#app`; with the backend OFF the Overview showed the red "Cannot reach the backend" box ("Cannot reach the backend at http://localhost:8000. Is it running?") with a "Try again" button and the red "Backend offline" pill (this closes the earlier open item, except Try again with the backend running was not shown); the Cost explorer placeholder; "← Home" returned to `#landing`.
NOT seen or verified: the six feature cards and their tags (scrolled out of view), the Log in and Sign up placeholder pages, browser Back button and reload behaviour, the narrow-window layout, Try again with the backend running. The user said (without showing output) that the earlier commit and checks were done as instructed; those outputs were not shown to the assistant.
DECISION PENDING (asked twice, not yet answered): Login and Register as (a) forms WITHOUT a backend (input checks and a clear "account system not built yet" notice on submit, no fake login; recommended), or (b) real accounts (new backend endpoints, users/companies collections, password hashing; new scope that needs explicit confirmation).

## B. Current project status

| Item | State |
|---|---|
| Environment, repo, skeleton | Working |
| Data generator | Working; verified by user |
| Tests | 209 passed on the user's machine (18 generator + 41 preprocessing + 7 analysis + 16 repository + 71 API/upload/cost + 25 forecasting + 16 ARIMA + 15 LSTM) |
| Preprocessing library (Step 3A) | Working; verified by user |
| Exploratory analysis (Step 3B) | Working; verified by user |
| FastAPI skeleton and API contract (Step 4) | Working; verified by user |
| MongoDB connection and storage layer (Step 5A) | Working; verified by user on real Atlas |
| Upload endpoint and cost summary (Step 5B) | Working; verified by user on real Atlas |
| Forecasting baseline and Linear Regression (Step 6) | Working; verified by user |
| ARIMA / SARIMA (Step 7A) | Working; verified by user (194 tests pass; evaluation output matches the reference) |
| LSTM (Step 7B) | Working; verified by user (209 tests pass; repeatable; worse than SARIMA and Linear Regression on this data) |
| Multi-horizon backtesting, `/forecast` endpoint (Steps 7C-7D) | Not started (backend work paused by the user) |
| Models, anomaly detection, recommendations | Not started |
| Frontend part 1 (React + Vite): shell, API client, Upload, shared states, Overview | Working; Upload (success and rejection) and Overview (real data) verified by the user (see the Frontend section for what is NOT verified). Cost explorer not built; Forecast, Anomalies, Recommendations are placeholders |
| Docker, CI, deployment | Not started |

**Verified results on the user's machine** (Windows, Python 3.12.0, pytest 9.2.0; pandas appears to be 3.x because warnings are named `Pandas4Warning`; exact versions are in the user's `requirements.lock.txt`):
- Billing rows 2920 | days 730 | 2024-01-01 to 2025-12-30 | mean daily cost 126.12 USD | total 92064.02 USD.
- Injected spikes (date, service, cost_usd): 2024-03-14 Database 50.84; 2024-05-20 Compute 141.94; 2024-09-22 Networking 21.66; 2025-01-19 Compute 127.49; 2025-04-22 Networking 27.22; 2025-05-22 Storage 76.74; 2025-07-31 Database 74.69; 2025-08-31 Database 41.94; 2025-10-18 Storage 97.75; 2025-11-22 Compute 154.36. (Last three are in the test period.)
- Resources: 60 rows (none 38, oversized 8, idle 5, unattached_storage 4, spiky_load 3, offhours 2).
- Line counts 2921 (billing) and 61 (resources), i.e. data rows plus header.
- Determinism: two runs gave identical SHA-256 (Windows, pandas 3.x; line endings are CRLF so hashes differ from Linux): billing `D517B23C3E1F1D38DEC2BEB03D216B5056D995AD2AC728472820BA4B73153A27`, resources `A5B769F34EE75818ECE8770F7A68F6B210B1F64DCD045DF5E617CD6EF5BCDCDE`.
- The same values were also seen in an assistant sandbox with two different library sets, so the generator output is stable across numpy/pandas versions (the tests check structure, not exact values).


**Verified in Step 3A (user's machine):** `pytest -v` 59 passed; `python scripts/preview_preprocessing.py` printed: valid file, 2920 rows, 730 days, services Compute/Database/Networking/Storage, 730 daily totals, by-service table (730, 4), 10 days with an injected spike, 723 usable days (2024-01-08 to 2025-12-30), split train 578 (2024-01-08 to 2025-08-07), fit 491 (to 2025-05-12), validation 87 (2025-05-13 to 2025-08-07), test 145 (2025-08-08 to 2025-12-30). First feature row: cost 111.12, lag_1 96.12, lag_7 119.17, rolling_7 112.115714.
**Git:** commit `ddd9014` (Step 2) and `d679c42` (pandas warning fix) are pushed to `origin/main` (GitHub user sanjibruj18, repo `cloudcost-ai`). The Step 3A source files were committed in an earlier commit (`35a3bb2` is the previous remote head); its exact contents were not shown to the assistant. UPDATE 20 Dec 2026: `git ls-files ml scripts` shows all Step 3A, 3B, 6 and 7A files tracked; `git log` shows `d29da03` (3B), `a8d4636` (Step 6) and `cacb87a` (Step 7A); HEAD equals origin/main and `git status --short` was clean. Commit `07662ef` carries a leftover template message ("Step N: <what was built>"); harmless, not rewritten.

**Known issues / limitations**
- Pandas deprecation warnings: FIXED in Step 3A (user confirmed `59 passed`, no warnings).
- Stray leftover files exist in the parent folder `E:\cloudcost-ai\` (an old `data_generator\` folder with `__init__.py` and `tests\`, plus `docs\` and a `pytest.ini`). They are outside the Git repository. Do not commit them; clean up later after checking.
- The `.venv` is at `E:\cloudcost-ai\.venv` (one level above the repo), which is fine because it is outside the repo.
- Synthetic data only; the daily totals follow a known formula, so results will not carry over to real bills (the report must say this).
- Small-service spikes (Networking, Storage) may be invisible in the daily total; per-service detection is required.
- Region/environment billing labels are cost-independent.

## C. Technical information

**Machine/environment:** Windows, PowerShell, Python 3.12.0, VS Code. Project root `E:\cloudcost-ai\cloudcost-ai` (Git repo, branch `main`, remote `origin` on GitHub). Activate venv: `E:\cloudcost-ai\.venv\Scripts\Activate.ps1` (prompt shows `(.venv)`).

**Folder structure (repo root):**
```
cloudcost-ai/
├── README.md, PROJECT_HANDOVER.md, TASK_TRACKER.md
├── .gitignore, .env.example, pytest.ini
├── requirements.txt, requirements-dev.txt, requirements.lock.txt
├── backend/
│   ├── app/{main.py, api/{health,routes}.py, core/config.py, schemas/contract.py}   (Step 4, done)
│   ├── app/db/{mongo.py, repository.py}   (Step 5A, done)
│   └── tests/{test_api.py, test_repository.py (5A)}
├── ml/
│   ├── preprocessing/{validation,aggregation,features,split}.py   (Step 3A, done)
│   ├── analysis/{stats,plots,eda}.py            (Step 3B, done)
│   ├── forecasting/{metrics,models,evaluate,reporting}.py (Step 6, done); {arima,comparison}.py (7A, done), lstm.py (7B, done)
│   ├── anomaly/, recommendations/   (empty packages so far)
│   └── tests/{test_preprocessing.py, test_analysis.py, test_forecasting.py (Step 6), test_arima.py (7A), test_lstm.py (7B)}
├── data_generator/{__init__,config,generate_billing,generate_resources,generate_all}.py
│   └── tests/{__init__,test_generator}.py
├── data/{raw,processed,sample}   (raw/processed contents gitignored; sample committed)
├── models/                  (gitignored contents)
├── scripts/{init_structure.py, check_env.py, preview_preprocessing.py, run_eda.py, export_openapi.py (Step 4), check_db.py (Step 5A)}
├── docs/data_schema.md, docs/figures/ (6 PNGs + eda_summary.md), docs/api_contract.md, docs/openapi.json, docs/mock/*.json (Step 4)
├── frontend/                (React + Vite, plain JavaScript: src/{main.jsx, App.jsx, index.css, screens.js}, src/api/client.js, src/format.js, src/components/StateViews.jsx, src/hooks/useCostSummary.js, src/Dashboard.jsx, src/hooks/useView.js, src/screens/{Placeholder.jsx, Upload.jsx, Overview.jsx, Landing.jsx, AccountPlaceholder.jsx}; node_modules and dist are git-ignored)
└── .github/workflows/       (NOT created yet)
```

**Dependencies (minimums; exact versions in the user's requirements.lock.txt):** fastapi>=0.110, uvicorn[standard]>=0.29, pydantic>=2.6, pydantic-settings>=2.2, python-multipart>=0.0.9, pymongo>=4.6, python-dotenv>=1.0, pandas>=2.1, numpy>=1.26, scikit-learn>=1.4, statsmodels>=0.14, matplotlib>=3.8, joblib>=1.3; dev: pytest>=8.0, httpx>=0.27, httpx2>=2.0, ruff>=0.4 (Step 5A adds certifi to runtime and mongomock to dev). Added in Step 7B: tensorflow 2.22.0 (keras 3.16.0). Frontend (in `frontend/package.json`): react ^19.3.1, react-dom ^19.3.1, recharts ^3.11.3; dev: vite ^8.4.3, @vitejs/plugin-react ^6.3.1, oxlint ^1.97.0 (Node v25.5.0, npm 11.8.0). Not yet added: Docker.

**Data contract** (full detail in `docs/data_schema.md`):
- Billing columns, in order: `date` (ISO string), `service` (Compute/Storage/Database/Networking), `usage_units`, `cost_usd`, `region` (us-east-1/us-west-2/eu-west-1), `environment` (production/staging/development), `dataset_type` (`synthetic_simulation`), `is_injected_anomaly` (bool).
- Resource columns, in order: `resource_id`, `service`, `resource_type`, `size`, `environment`, `region`, `avg_cpu_pct`, `p95_cpu_pct`, `peak_cpu_pct`, `observation_days` (14), `hours_running_per_week` (168 = all week), `attached` (bool), `monthly_cost_usd`, `planted_issue`, `dataset_type`.
- Upload endpoint must accept the billing columns; `is_injected_anomaly` optional for uploads and used only for evaluation.

**Environment variables (`.env.example`; real `.env` never committed):** `MONGODB_URI`, `MONGODB_DB_NAME=cloudcost`, `MAX_UPLOAD_MB=10`. No secrets are recorded here.

**Commands (PowerShell, from `E:\cloudcost-ai\cloudcost-ai` with venv active):**
```
python scripts/check_env.py
python -m data_generator.generate_all     # regenerates all CSVs
pytest -v                                 # 209 tests verified
python scripts/run_forecast_eval.py       # Step 6: baseline vs Linear Regression (verified)
python scripts/run_arima_eval.py          # Step 7A: all models incl. ARIMA/SARIMA on one test set (verified)
python scripts/run_lstm_eval.py           # Step 7B: baseline, LR, SARIMA and LSTM on one test set (verified; takes a few minutes)
python scripts/check_db.py                # tests the real Atlas connection (needs .env); verified
python scripts/preview_preprocessing.py   # runs load -> aggregate -> features -> split
python scripts/run_eda.py                 # figures + docs/figures/eda_summary.md
uvicorn backend.app.main:app --reload --port 8000   # Step 4 API; docs at http://localhost:8000/docs
```

**Built (Step 5B):** POST /datasets/upload, GET /cost/summary. **Planned (NOT implemented):** endpoints GET /forecast, GET /anomalies, GET /recommendations, POST /recommendations/{id}/review; MongoDB collections (datasets and billing_records already exist; still to create:) resources, forecast_runs, anomaly_events, recommendations, reviews; each forecast run stores training/test periods, settings, feature version and metrics. Models are trained offline and results saved; the dashboard reads saved results.

**Architecture:**
```
data_generator -> CSV -> ml/preprocessing -> ml/forecasting, ml/anomaly, ml/recommendations
                                                |
React (localhost:5173) <-- JSON/HTTP --> FastAPI (localhost:8000) <--> MongoDB Atlas
```
`ml/` is a pure Python library (no web/DB code).

**Module independence:** data_generator (Shivani; depends only on schema), ml (Sanjib; DataFrame schema), backend (Shankadeep; schema + API contract), frontend (Isha; API contract only, mock JSON).

## D. Development progress

1. Environment setup: **DONE**
2. Data generator: **DONE**
3A. Preprocessing library: **DONE**
3B. Exploratory analysis (figures, ADF stationarity test, ACF/PACF): **DONE**
4. FastAPI skeleton, health check, API contract in `docs/`: **DONE**
5A. MongoDB Atlas connection and storage layer: **DONE**
5B. Upload endpoint (`POST /datasets/upload`) and `GET /cost/summary`: **DONE**
6. Seasonal-naive and Linear Regression with fair evaluation: **DONE**
7A. ARIMA/SARIMA, same test set and one-day-ahead task: **DONE**
7B. LSTM (add TensorFlow), same test set: **DONE**
7C. 7- and 30-day horizons with rolling-origin backtesting; final model choice: NOT STARTED
7D. Wire `GET /forecast` and store forecast runs in MongoDB: NOT STARTED
8. Anomaly detection (28-day rule, MAD, per-service) with precision and recall
9. Resource recommendation engine
10. React frontend, screens, review workflow: **IN PROGRESS** (follows `CloudCost_AI___Website_Pages_Plan.xlsx`; Phase 1: shell, Upload, shared states and Overview done; Landing page built (Phase 3); Login and Register pages requested, forms-only version pending the user's decision; Upload upgrade and Cost explorer still open; Phase 2 waits for backend Steps 7D, 8, 9)
11. Testing, Docker, GitHub Actions, deployment
12. Report updates

Timeline: W1 17-23 Dec; W2 24-30 Dec; W3 31 Dec-6 Jan; W4 7-13 Jan (freeze features); W5 14-20 Jan; W6 21-27 Jan.
Dependencies/risks: schema drift (guard with `docs/data_schema.md` and tests); late frontend-backend integration (agree API contract in Step 4); LSTM may underperform regression (report honestly); the plan expects all models scored on the same test set.

## E. Exact next step

**Backend work stays PAUSED at the user's request** (Steps 7C, 7D, 8, 9 NOT STARTED); the backend is started only for tests. The frontend follows `CloudCost_AI___Website_Pages_Plan.xlsx`.

**Frontend step 7: Login and Register pages.** Wait for the user's answer (forms-only without a backend, recommended, or real accounts). For forms-only: `src/screens/Login.jsx` and `Register.jsx` (the plan's Company Registration is multi-step: company, admin user, plan; keep it simple and confirm with the user), input checks in the browser, a clear "account system not built yet" notice on submit, NO fake login, no passwords stored or sent anywhere. Replace `AccountPlaceholder.jsx` only after the user has seen the new pages. Real accounts would be new backend scope and need the user's explicit confirmation first.
**Then the open Phase 1 items:** Upload upgrade (drag-and-drop, sample file download after asking the user, validation result with row numbers only if the backend messages contain them), Cost explorer (filters from `available_filters`, charts, sortable table, CSV export), then update this handover and ask the user whether to resume the backend (7C, 7D, 8, 9) for Phase 2. Phases 4 and 5 (billing, subscriptions, admin, extras) still need the user's explicit confirmation; the submission/viva deadline is still unknown (asked, not answered).

**Open small items:** the 404 status code (see the step 6 paragraph), Try again on the Overview with the backend running, the feature cards, Log in and Sign up pages, Back button and reload, narrow-window layout, the Upload non-CSV check and offline box, `git log` to confirm the commits of steps 4 and 5, the cause of the earlier database 503, and the three identical datasets in Atlas. Never ask the user for `.env` or the connection string.

---

## Copy-paste prompt for a new Claude conversation

Attach `PROJECT_HANDOVER.md` and `TASK_TRACKER.md` (ideally also the three original PDFs) and paste:

> I am continuing a final-year CSE project (AI-Powered Cloud Cost Optimization & Forecasting Platform) from a previous conversation you cannot see. The attached PROJECT_HANDOVER.md is the single source of truth (with TASK_TRACKER.md for status): read both fully, including the working rules in section 0. I use Windows PowerShell and my project root is E:\cloudcost-ai\cloudcost-ai. Do not assume anything not written there, and do not claim anything is implemented or tested unless the document says I verified it. Follow the roadmap in section D, give me one beginner-friendly step at a time, and start with the "Exact next step" in section E. After each step, show the progress summary and update both files before asking me to proceed.

```
I am continuing the final-year CSE project "AI-Powered Cloud Cost Optimization & Forecasting Platform" (CSE/26/GROUP/02) from a previous conversation you cannot see. Repo: https://github.com/sanjibruj18/cloudcost-ai . I attached PROJECT_HANDOVER.md and TASK_TRACKER.md; they are the single source of truth. Read both fully, including section 0. Do not add features or change scope without asking. My setup: Windows PowerShell, Python 3.12, project root E:\cloudcost-ai\cloudcost-ai. Guide me like a beginner, one step at a time, with exact paths, complete code, commands, tests and expected output; wait for my output. Never claim anything is implemented or tested unless I showed the output. Never ask for passwords or connection strings. Before writing code: (1) summarise the state (verified vs unverified), (2) give commands to check my copy matches, (3) state the Exact next step from section E. Then wait.
```