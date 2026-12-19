# PROJECT_HANDOVER.md

**Project:** AI-Powered Cloud Cost Optimization & Forecasting Platform
**Group:** CSE/26/GROUP/02, Asansol Engineering College (Project No. CSE/26/PROJECT/31)
**Team:** Shankadeep Dey (Leader, 108001241023), Sanjib Ruj (108001241021), Isha Dutta (108001241010), Shivani Kumari Shaw (108001241025)
**Guide:** Pranabes Gangopadhyay
**Handover version:** 4 (after Step 3B: exploratory analysis; Step 4 built, awaiting user verification)
**Last updated:** 18 December 2026 (evening)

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

## B. Current project status

| Item | State |
|---|---|
| Environment, repo, skeleton | Working |
| Data generator | Working; verified by user |
| Tests | 66 passed on the user's machine (18 generator + 41 preprocessing + 7 analysis) |
| Preprocessing library (Step 3A) | Working; verified by user |
| Exploratory analysis (Step 3B) | Working; verified by user |
| FastAPI skeleton and API contract (Step 4) | Code written and tested by the assistant only; NOT yet run by the user |
| Models, anomaly detection, recommendations | Not started |
| Backend (FastAPI), MongoDB, frontend | Not started |
| Docker, CI, deployment | Not started |

**Verified results on the user's machine** (Windows, Python 3.12.0, pytest 9.2.0; pandas appears to be 3.x because warnings are named `Pandas4Warning`; exact versions are in the user's `requirements.lock.txt`):
- Billing rows 2920 | days 730 | 2024-01-01 to 2025-12-30 | mean daily cost 126.12 USD | total 92064.02 USD.
- Injected spikes (date, service, cost_usd): 2024-03-14 Database 50.84; 2024-05-20 Compute 141.94; 2024-09-22 Networking 21.66; 2025-01-19 Compute 127.49; 2025-04-22 Networking 27.22; 2025-05-22 Storage 76.74; 2025-07-31 Database 74.69; 2025-08-31 Database 41.94; 2025-10-18 Storage 97.75; 2025-11-22 Compute 154.36. (Last three are in the test period.)
- Resources: 60 rows (none 38, oversized 8, idle 5, unattached_storage 4, spiky_load 3, offhours 2).
- Line counts 2921 (billing) and 61 (resources), i.e. data rows plus header.
- Determinism: two runs gave identical SHA-256 (Windows, pandas 3.x; line endings are CRLF so hashes differ from Linux): billing `D517B23C3E1F1D38DEC2BEB03D216B5056D995AD2AC728472820BA4B73153A27`, resources `A5B769F34EE75818ECE8770F7A68F6B210B1F64DCD045DF5E617CD6EF5BCDCDE`.
- The same values were also seen in an assistant sandbox with two different library sets, so the generator output is stable across numpy/pandas versions (the tests check structure, not exact values).


**Verified in Step 3A (user's machine):** `pytest -v` 59 passed; `python scripts/preview_preprocessing.py` printed: valid file, 2920 rows, 730 days, services Compute/Database/Networking/Storage, 730 daily totals, by-service table (730, 4), 10 days with an injected spike, 723 usable days (2024-01-08 to 2025-12-30), split train 578 (2024-01-08 to 2025-08-07), fit 491 (to 2025-05-12), validation 87 (2025-05-13 to 2025-08-07), test 145 (2025-08-08 to 2025-12-30). First feature row: cost 111.12, lag_1 96.12, lag_7 119.17, rolling_7 112.115714.
**Git:** commit `ddd9014` (Step 2) and `d679c42` (pandas warning fix) are pushed to `origin/main` (GitHub user sanjibruj18, repo `cloudcost-ai`). The Step 3A source files were committed in an earlier commit (`35a3bb2` is the previous remote head); its exact contents were not shown to the assistant, so confirm with `git ls-files ml scripts *.md`.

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
├── backend/{app/{api,core,db,schemas,services},tests}   (empty packages so far)
├── ml/
│   ├── preprocessing/{validation,aggregation,features,split}.py   (Step 3A, done)
│   ├── analysis/{stats,plots,eda}.py            (Step 3B, done)
│   ├── forecasting/, anomaly/, recommendations/   (empty packages so far)
│   └── tests/{test_preprocessing.py, test_analysis.py (3B)}
├── data_generator/{__init__,config,generate_billing,generate_resources,generate_all}.py
│   └── tests/{__init__,test_generator}.py
├── data/{raw,processed,sample}   (raw/processed contents gitignored; sample committed)
├── models/                  (gitignored contents)
├── scripts/{init_structure.py, check_env.py, preview_preprocessing.py, run_eda.py, export_openapi.py (Step 4)}
├── docs/data_schema.md, docs/figures/ (6 PNGs + eda_summary.md), docs/api_contract.md, docs/openapi.json, docs/mock/*.json (Step 4)
├── frontend/                (NOT created yet)
└── .github/workflows/       (NOT created yet)
```

**Dependencies (minimums; exact versions in the user's requirements.lock.txt):** fastapi>=0.110, uvicorn[standard]>=0.29, pydantic>=2.6, pydantic-settings>=2.2, python-multipart>=0.0.9, pymongo>=4.6, python-dotenv>=1.0, pandas>=2.1, numpy>=1.26, scikit-learn>=1.4, statsmodels>=0.14, matplotlib>=3.8, joblib>=1.3; dev: pytest>=8.0, httpx>=0.27, ruff>=0.4. Not yet added: tensorflow (LSTM step), React/Recharts (frontend), Docker.

**Data contract** (full detail in `docs/data_schema.md`):
- Billing columns, in order: `date` (ISO string), `service` (Compute/Storage/Database/Networking), `usage_units`, `cost_usd`, `region` (us-east-1/us-west-2/eu-west-1), `environment` (production/staging/development), `dataset_type` (`synthetic_simulation`), `is_injected_anomaly` (bool).
- Resource columns, in order: `resource_id`, `service`, `resource_type`, `size`, `environment`, `region`, `avg_cpu_pct`, `p95_cpu_pct`, `peak_cpu_pct`, `observation_days` (14), `hours_running_per_week` (168 = all week), `attached` (bool), `monthly_cost_usd`, `planted_issue`, `dataset_type`.
- Upload endpoint must accept the billing columns; `is_injected_anomaly` optional for uploads and used only for evaluation.

**Environment variables (`.env.example`; real `.env` never committed):** `MONGODB_URI`, `MONGODB_DB_NAME=cloudcost`, `MAX_UPLOAD_MB=10`. No secrets are recorded here.

**Commands (PowerShell, from `E:\cloudcost-ai\cloudcost-ai` with venv active):**
```
python scripts/check_env.py
python -m data_generator.generate_all     # regenerates all CSVs
pytest -v                                 # 66 tests verified (Step 4 adds more)
python scripts/preview_preprocessing.py   # runs load -> aggregate -> features -> split
python scripts/run_eda.py                 # figures + docs/figures/eda_summary.md
uvicorn backend.app.main:app --reload --port 8000   # Step 4 API; docs at http://localhost:8000/docs
```

**Planned (NOT implemented):** endpoints POST /datasets/upload, GET /cost/summary, GET /forecast, GET /anomalies, GET /recommendations, POST /recommendations/{id}/review; MongoDB collections datasets, billing_records, resources, forecast_runs, anomaly_events, recommendations, reviews; each forecast run stores training/test periods, settings, feature version and metrics. Models are trained offline and results saved; the dashboard reads saved results.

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
4. FastAPI skeleton, health check, API contract in `docs/`: **BUILT, AWAITING USER VERIFICATION**
5. MongoDB Atlas connection, upload and validation endpoint
6. Seasonal-naive and Linear Regression with fair evaluation
7. ARIMA/SARIMA then LSTM (add TensorFlow), same test set; 7 and 30-day horizons with rolling-origin backtesting
8. Anomaly detection (28-day rule, MAD, per-service) with precision and recall
9. Resource recommendation engine
10. React frontend, screens, review workflow
11. Testing, Docker, GitHub Actions, deployment
12. Report updates

Timeline: W1 17-23 Dec; W2 24-30 Dec; W3 31 Dec-6 Jan; W4 7-13 Jan (freeze features); W5 14-20 Jan; W6 21-27 Jan.
Dependencies/risks: schema drift (guard with `docs/data_schema.md` and tests); late frontend-backend integration (agree API contract in Step 4); LSTM may underperform regression (report honestly); the plan expects all models scored on the same test set.

## E. Exact next step

**Step 4: FastAPI skeleton and API contract. The assistant has written and tested it (sandbox only); the user has NOT yet run it.**
Files: `backend/app/core/config.py` (Settings via environment variables), `backend/app/schemas/contract.py` (Pydantic models with examples = the API contract), `backend/app/api/health.py`, `backend/app/api/routes.py` (the 6 contract endpoints; all return HTTP 501 "Not implemented yet" until their step), `backend/app/main.py` (app factory, CORS for http://localhost:5173), `backend/tests/test_api.py`, `scripts/export_openapi.py` (writes `docs/openapi.json` and `docs/mock/*.json`), `docs/api_contract.md`; `.env.example` updated (adds APP_ENV, CORS_ORIGINS).
Run: `uvicorn backend.app.main:app --reload --port 8000`, then open http://localhost:8000/health and http://localhost:8000/docs.
After the user confirms, update this handover and TASK_TRACKER.md with their real results.

**After Step 4: Step 5: MongoDB Atlas connection and the upload endpoint** (replace the 501 stub for `POST /datasets/upload` using `ml.preprocessing.validation.load_billing`; create the Atlas M0 cluster; store datasets and billing_records). Prerequisite: Step 4 confirmed.

---

## Copy-paste prompt for a new Claude conversation

Attach `PROJECT_HANDOVER.md` and `TASK_TRACKER.md` (ideally also the three original PDFs) and paste:

> I am continuing a final-year CSE project (AI-Powered Cloud Cost Optimization & Forecasting Platform) from a previous conversation you cannot see. The attached PROJECT_HANDOVER.md is the single source of truth (with TASK_TRACKER.md for status): read both fully, including the working rules in section 0. I use Windows PowerShell and my project root is E:\cloudcost-ai\cloudcost-ai. Do not assume anything not written there, and do not claim anything is implemented or tested unless the document says I verified it. Follow the roadmap in section D, give me one beginner-friendly step at a time, and start with the "Exact next step" in section E. After each step, show the progress summary and update both files before asking me to proceed.