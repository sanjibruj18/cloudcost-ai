# TASK_TRACKER.md

Project: AI-Powered Cloud Cost Optimization & Forecasting Platform (CSE/26/GROUP/02)
Last updated: 20 December 2026 (after accounts step A2)

Status legend: DONE = built and verified by the user on their machine | IN PROGRESS | NOT STARTED.
Only mark DONE when the user has run it and shown the output.

## Roadmap status

| # | Step | Plan week | Status | Verification evidence |
|---|------|-----------|--------|-----------------------|
| 1 | Environment setup, repo, folder skeleton | W1 | DONE | User confirmed all commands ran; raw `check_env.py` output not shared |
| 2 | Data generator (billing + resources) | W1 | DONE | `generate_all` output matched reference; `pytest`: 18 passed; line counts 2921 and 61; identical SHA-256 on two runs |
| 3A | Preprocessing library (validation, aggregation, features, split) | W1-2 | DONE | `pytest`: 59 passed, no warnings; `preview_preprocessing.py` output matched reference (723 usable days; train 578, test 145); pushed to GitHub |
| 3B | Exploratory analysis (figures, ADF test, ACF/PACF) | W1-2 | DONE | `pytest -q`: 66 passed; `run_eda.py` output matched reference (ADF level p=0.7769, first difference stationary); 6 figures + summary written |
| 4 | FastAPI skeleton, health check, API contract in `docs/` | W1-2 | DONE | `pytest -q`: 103 passed; server ran on port 8000; /health ok; /forecast horizon=7 -> 501, horizon=5 -> 422; /docs 200; openapi.json and 9 mock files exported |
| 5A | MongoDB Atlas connection and storage layer (+ `check_db.py`) | W2 | DONE | `pytest -q`: 119 passed; `check_db.py` against real Atlas: connected (server 8.0.40), saved/read back 360 rows, all matches True, 0 leftovers, DATABASE CHECK PASSED; pushed (3f7092f) |
| 5B | Upload endpoint and cost summary | W2 | DONE | `pytest -q`: 153 passed; real upload returned 200 (ds_0001, 2,920 rows in Atlas); cost summary total 92064.02, avg 126.12, Compute Feb 2024 = 1701.08; invalid filter -> 422; README upload -> 422; pushed (7e3a87d, b664192) |
| 6 | Seasonal-naive and Linear Regression, fair evaluation | W2 | DONE | `pytest -q`: 178 passed; `run_forecast_eval.py` matched reference: test MAE naive 6.893, LR numeric 6.657, LR one-hot 5.627 (18.4% better than naive); one-hot chosen on validation (3.814) |
| 7A | ARIMA/SARIMA on the same one-day-ahead task | W3 | DONE | `pytest -q`: 194 passed; `run_arima_eval.py` matched reference: test MAE sarima_011_011_7 5.127 (25.6% better than naive), LR 5.627, arima_212 10.246; sarima_011_011_7 chosen on validation (3.948); code pushed (cacb87a) |
| 7B | LSTM (add TensorFlow), same test set | W3 | DONE | `pytest -q`: 209 passed; `run_lstm_eval.py` run twice, identical output; test MAE lstm_16 9.195 (-33.4% vs naive), lstm_32 9.509; lstm_16 chosen on validation (4.750); worse than SARIMA 5.127 and LR 5.627 |
| 7C | 7- and 30-day horizons, rolling-origin backtesting, final model choice | W3 | NOT STARTED (paused by the user) | |
| 7D | Wire `GET /forecast`, store forecast runs in MongoDB | W3 | NOT STARTED | |
| 8 | Anomaly detection (28-day rule, MAD, per-service, precision/recall) | W3 | NOT STARTED | |
| 9 | Resource recommendation engine | W4 | NOT STARTED | |
| 10 | React frontend (6 screens, review workflow) | W2-4 | IN PROGRESS (Phase 1: shell, Upload, shared states, Overview done; Landing page built; Login/Register pending the user's decision; Upload upgrade and Cost explorer open) | Upload and Overview verified against real data; Overview offline box and Landing page seen in the user's screen recording; `npm run lint` 0 errors, `npm run build` ok (626 modules). Not verified: 404 status code, Try again with the backend running, Login/Sign up placeholder pages, narrow-window layout |
| 10A | Accounts: register company, login, /auth/me, then frontend pages (ADDED by the user's decision on 20 Dec 2026; beyond the approved plan) | extra | IN PROGRESS (A2 done: Argon2 hashing, JWT tokens, user and company storage; A3 endpoints next) | `pytest -q`: 233 passed (24 new); Argon2 and JWT smoke tests ok; JWT_SECRET set in .env (length 64, git-ignored); not yet committed; not yet tested on real Atlas |
| 11 | Testing, Docker, GitHub Actions, deployment | W5 | NOT STARTED | |
| 12 | Report updates, slides, viva rehearsal | W6 | NOT STARTED | |

## Frontend part 1 detail (Step 10, in progress)

Delivered: `frontend/` (React 19 + Vite 8, plain JavaScript, Recharts installed, Oxlint): `src/{main.jsx, App.jsx, index.css, screens.js}`, `src/api/client.js`, `src/screens/{Placeholder.jsx, Upload.jsx}`. Setup: Node v25.5.0, npm 11.8.0, create-vite 9.4.1. Pushed in `811f0d2` (project, shell, API client, placeholders) and `2b5a82e` (Upload screen).
Verified (user's machine): lint 0 warnings and 0 errors; build ok; dev server on http://localhost:5173; shell screenshot with the backend off (dark navy, six menu items, demo pill, red "Backend offline" pill); with the backend on, green "Backend online" pill; real upload of `data/raw/synthetic_cloud_billing_dataset.csv` -> green box ds_0002, 2,920 rows, 730 days, 2024-01-01 to 2025-12-30; broken CSV -> red box "The file was rejected" with "Missing required column(s): cost_usd, region, environment."; `GET /cost/summary` afterwards -> ds_0002, 730 days, total 92064.02, average 126.12 (the rejected file stored nothing).
Not verified: clicking all menu items, non-CSV check (README.md), "Cannot reach the backend" upload box, uvicorn log lines (200/422), 413 and 503 boxes. No automated frontend tests yet (Step 11).
Not built at that time: Overview, Cost explorer (see the step 4-5 detail below). Forecast, Anomalies and Recommendations stay placeholders until their endpoints exist (Steps 7D, 8, 9).

## Frontend steps 4 and 5 detail (Step 10, in progress)

Page plan: the user supplied `CloudCost_AI___Website_Pages_Plan.xlsx` (39 pages, 5 phases) as the frontend source of truth. Phases 1 and 2 = the six approved screens; Phases 3 to 5 (login, registration, pricing, simulated payments, roles, admin) need new backend work beyond the approved Development Plan and need the user's explicit confirmation first.
Step 4 delivered: `src/components/StateViews.jsx` (loading, error, empty), `src/hooks/useCostSummary.js`, styles. Lint and build passed; commit not confirmed to the assistant.
Step 5 delivered: `src/format.js`, `src/screens/Overview.jsx`, `App.jsx` and `index.css` changes. Verified: lint 0 errors (11 files); build ok (622 modules, 641 kB JS, Vite chunk-size warning only). Seen on screen (user's screen recording): spinner then data for ds_0002 (later ds_0003): Total $92,064.02, Daily average $126.12, Top service Compute $45,218.77 (49.1%), two "Not available yet" cards, line chart with tooltips and spikes, service bars matching the API output (Compute 45218.77 / 49.12, Storage 21359.84 / 23.2, Database 17817.27 / 19.35, Networking 7668.14 / 8.33; sum 92064.02), alerts panel "Not available yet".
Not verified: Overview offline state and Try again, HTTP 404 mapping (the `ds_9999` call failed with "Unable to connect" because the backend was off), empty state on screen, Upload non-CSV check and offline box.
Cosmetic: five KPI cards wrap 4 + 1 at the recorded window width.

## Frontend step 6 detail (Landing page; Step 10, in progress)

Requested by the user ("log in page, register page, and landing page"); treated as a go-ahead for the PAGES only, not for a backend account system (none exists; new scope, needs explicit confirmation).
Delivered: `src/hooks/useView.js` (views in the URL hash), `src/Dashboard.jsx`, `src/App.jsx` (view chooser), `src/screens/Landing.jsx`, `src/screens/AccountPlaceholder.jsx` ("Not built yet" pages for Log in and Sign up), landing styles.
Verified: lint 0 errors (15 files); build ok (626 modules); `git status` showed exactly the six expected files; screen recording shows the landing page, navigation to the dashboard, the Overview offline error box with Try again (backend off), the Cost explorer placeholder and the Home button. The 404 query returned the message `Dataset 'ds_9999' not found.`, status code not shown.
Not verified: feature cards (not in view), Log in and Sign up placeholder pages, Back button and reload, narrow layout, Try again with the backend running.
Pending decision: Login and Register as forms without a backend (recommended) or real accounts.

## Accounts detail (10A; added by the user's decision)

Scope decision (20 Dec 2026): the user asked for real login, register and sign up with a backend, after being told it is beyond the approved Development Plan. Design: `/auth/register-company`, `/auth/login`, `/auth/me`; Argon2id password hashes; JWT (HS256, 60 minutes) with `JWT_SECRET` only in `.env`; `companies` and `users` collections with sequential ids and a unique lower-case email; `sessionStorage` on the frontend. Not included: emails (forgot-password, verification), plan and payment steps, rate limiting, and company-scoped data (datasets and cost endpoints stay global and open until the user decides).
Step A2 delivered: `core/config.py` (jwt_secret, access_token_minutes), `db/mongo.py` (COMPANIES, USERS, indexes), `core/security.py`, `db/users.py`, `tests/test_accounts.py` (24 tests); packages argon2-cffi 25.1.0, PyJWT 2.15.1, email-validator 2.4.0.
Verified (user's machine): package versions; Argon2 and JWT smoke tests; 24 new tests passed in 2.13 s; 233 tests in total in 71.01 s; `.env` has a 64-character JWT_SECRET and is git-ignored; `git status` lists the expected files.
Not verified: real Atlas (unique email index), the `.env.example` line, commit and push.

## Step 7B detail

Delivered: `ml/forecasting/lstm.py`, `ml/tests/test_lstm.py` (15 tests), `scripts/run_lstm_eval.py`; TensorFlow 2.22.0 / Keras 3.16.0 added to `requirements.txt` (`tensorflow>=2.16`) and `requirements.lock.txt` (61f87e9); outputs `docs/figures/lstm_test_predictions.png`, `lstm_results.md`, and `model_mae_comparison.png` (overwritten, now includes the LSTMs).
Verified (user's machine): 209 tests passed (15 new); two runs of `run_lstm_eval.py` gave identical console output. Same test set (145 days). VALIDATION MAE: lstm_16 4.750, lstm_32 5.570 (LR 3.814, SARIMA 3.948, naive 5.293). TEST MAE / RMSE / MAPE%: lstm_16 9.195 / 14.716 / 6.088 (-33.4% vs naive); lstm_32 9.509 / 15.232 / 6.311 (-37.9%); for comparison seasonal_naive 6.893, linear_regression 5.627, sarima_011_011_7 5.127. Without the 3 spike days (142 days) MAE: lstm_16 8.054, lstm_32 8.364, SARIMA 3.954, LR 4.473. Training: lstm_16 22 epochs (best 7), lstm_32 39 epochs (best 24).
Finding: the LSTM is worse than Linear Regression and SARIMA on validation and on test, and worse than seasonal-naive on test. Reported as it is; valid for this setup only (window 14, two sizes, little tuning, 578 training rows). Figures not yet visually reviewed with the assistant.

## Step 7A detail

Delivered: `ml/forecasting/{arima,comparison}.py`, `scripts/run_arima_eval.py`, `ml/tests/test_arima.py` (16 tests); outputs `docs/figures/arima_test_predictions.png`, `model_mae_comparison.png`, `arima_results.md`.
Verified (user's machine): 194 tests passed. Same test set (145 days, 2025-08-08 to 2025-12-30). VALIDATION MAE: seasonal_naive 5.293, linear_regression 3.814, arima_212 8.070, sarima_011_011_7 3.948, sarima_111_011_7 3.950, sarima_111_111_7 3.990, sarima_212_111_7 3.999. TEST MAE / RMSE / MAPE%: seasonal_naive 6.893 / 14.913 / 4.744; linear_regression 5.627 / 11.303 / 3.744; arima_212 10.246 / 14.778 / 7.255 (-48.6% vs naive); sarima_011_011_7 5.127 / 10.998 / 3.421 (+25.6%); sarima_111_011_7 5.166; sarima_111_111_7 5.192; sarima_212_111_7 5.279. Without the 3 spike days (142 days) MAE: sarima_011_011_7 3.954, LR 4.473, naive 5.728. AIC on train: sarima_011_011_7 3813.8 (lowest); all fits converged; arima_212 had 1 fit warning.
Finding: the report's non-seasonal ARIMA(2,1,2) is the worst model under a fair evaluation; seasonal (7-day) SARIMA is best on test, while Linear Regression is best on validation (3.814 vs 3.948). One split cannot settle the final model; decide after LSTM (7B) and rolling-origin backtesting (7C). Figures not yet visually reviewed with the assistant.

## Step 6 detail

Delivered: `ml/forecasting/{metrics,models,evaluate,reporting}.py`, `scripts/run_forecast_eval.py`, `ml/tests/test_forecasting.py` (25 tests); outputs `docs/figures/forecast_*.png` and `forecast_results.md`.
Verified (user's machine): 178 tests passed. Test set 2025-08-08 to 2025-12-30 (145 days): seasonal-naive MAE 6.893, Linear Regression (numeric calendar) 6.657, Linear Regression (one-hot calendar, chosen on validation) 5.627; RMSE 14.913 / 12.097 / 11.303; MAPE 4.744 / 4.518 / 3.744 %. Old report figures are not reproducible and are not to be quoted.

## Step 5B detail

Delivered: `backend/app/api/deps.py`, `backend/app/services/cost.py`, real handlers in `routes.py`, `main.py` (lifespan, 503 handler), `AvailableFilters` in the contract, `backend/tests/test_upload_and_cost.py`; updated `test_api.py` and `docs/api_contract.md`.
Verified (user's machine, real Atlas): 153 tests passed; the real 2,920-row file uploaded as ds_0001; cost summary values match the generator exactly; filters, 422/404/413/503 behaviours as designed.

## Step 5A detail

Delivered: `backend/app/db/{mongo.py, repository.py}`, `scripts/check_db.py`, `backend/tests/test_repository.py` (16 tests); `config.py` gained `mongodb_timeout_ms`; `certifi` and `mongomock` added to the requirements files.
Verified (user's machine): 119 tests passed; real Atlas M0 cluster reachable, indexes created, round trip of the 90-day sample matched, cleanup left 0 documents. Atlas setup done by the user (cluster, database user, IP access, `.env`); the connection string is never committed or shared.

## Step 4 detail

Delivered: `backend/app/{main.py, core/config.py, api/health.py, api/routes.py, schemas/contract.py}`, `backend/tests/test_api.py` (37 tests), `scripts/export_openapi.py`, `docs/api_contract.md`, `docs/openapi.json`, `docs/mock/*.json` (illustrative values only). Added `httpx2` to `requirements-dev.txt`.
Verified (user's machine): 103 tests passed; API served on http://localhost:8000; unbuilt endpoints return 501; invalid values return 422; Swagger docs at /docs.

## Step 3B detail

Delivered: `ml/analysis/{stats,plots,eda}.py`, `scripts/run_eda.py`, `ml/tests/test_analysis.py` (7 tests); output in `docs/figures/` (6 PNGs + `eda_summary.md`).
Verified (user's machine): 66 tests passed. Key results: weekend cost about 12-13% below average; level series non-stationary (ADF p=0.7769), first difference stationary (d=1 justified), lag-7 seasonal difference also stationary; Storage grows fastest (+57.65%) and Compute slowest among the large services.

## Step 3A detail

Delivered files: `ml/preprocessing/validation.py`, `aggregation.py`, `features.py`, `split.py`; `ml/tests/test_preprocessing.py` (41 tests); `scripts/preview_preprocessing.py`. Also fixed pandas `dayofweek`/`dayofyear` deprecation warnings in the generator and its test.

Verified results (user's machine): 59 tests passed with no warnings; 2920 rows / 730 days validated with 0 errors and 0 warnings; 730 daily totals; 723 usable feature days (2024-01-08 to 2025-12-30); split train 578 / fit 491 / validation 87 / test 145 with test starting 2025-08-08.

## Step 2 detail

Delivered files (all in `E:\cloudcost-ai\cloudcost-ai`):
- `data_generator/config.py`, `generate_billing.py`, `generate_resources.py`, `generate_all.py`
- `data_generator/tests/__init__.py`, `data_generator/tests/test_generator.py` (18 tests)
- `docs/data_schema.md`
- `pytest.ini` modified (adds `data_generator/tests`)
- Generated: `data/raw/*.csv` (gitignored), `data/sample/billing_sample.csv`, `data/sample/resources_sample.csv`

Verified results (user's machine, Windows, Python 3.12.0):
- Billing rows 2920, 730 days, 2024-01-01 to 2025-12-30; mean daily cost 126.12 USD; total 92064.02 USD.
- 10 injected service-level spikes (Compute 3, Database 3, Storage 2, Networking 2); 3 fall in the test period.
- 60 resources: none 38, oversized 8, idle 5, unattached_storage 4, spiky_load 3, offhours 2.
- 18 tests passed in about 1.2 s.

## Known issues / to do

| Item | Severity | Plan |
|------|----------|------|
| `GET /cost/summary` returned 503 "database unavailable" at the start of the frontend test session, then worked minutes later; cause unknown, `check_db.py` not run | Medium (viva demo) | Ask the user what changed. Likely but unconfirmed: Atlas Network Access (changed public IP). Before the viva, allow the demo network's IP in Atlas |
| Overview "Try again" with the backend running not shown (the HTTP 404 status for a missing dataset is now CONFIRMED: 404) | Low | Click Try again on the Overview with the backend on |
| User's page plan has 39 pages; Phases 3 to 5 are beyond the approved Development Plan and need new backend endpoints; submission/viva deadline unknown | Medium | Finish Phase 1, resume the backend for Phase 2, ask for explicit confirmation and the deadline before Phases 3 to 5 |
| Vite warns about a 641 kB JavaScript chunk | Low | Ignore for the local demo; revisit at deployment (Step 11) |
| Upload screen checks not yet reported: non-CSV (README.md), "Cannot reach the backend" box, uvicorn log lines, menu click-through | Low | User to run when convenient |
| Atlas holds THREE identical datasets: ds_0001, ds_0002, ds_0003 (the same file uploaded three times); ds_0003 is the "latest"; no delete endpoint | Low | Leave; do not upload again without a reason. A delete or list-datasets endpoint would be new backend scope (plan page "Datasets"; open question in the API contract) |
| Unused Vite template files in `frontend/src/assets` and `frontend/public/icons.svg` | Low | Delete later |
| Node v25.5.0 is a non-LTS "Current" release | Low | Works with Vite 8; mention if a package warns |
| Account data is not company-scoped: datasets and cost endpoints stay global and open to anyone; a login page does not protect the dashboard data | Medium | Ask the user after the accounts work whether to scope data per company (changes upload and cost summary) |
| No rate limiting or lockout against password guessing on /auth/login (not yet built) | Medium | Mention in the report; add a simple limit if the user wants |
| `JWT_SECRET=...` placeholder line not confirmed in `.env.example` | Low | User to add; the real secret stays only in `.env` |
| Commit `07662ef` has the template message "Step N: <what was built>" | Low | Harmless; not rewriting history. Git tracking of Steps 3A to 7A confirmed on 20 Dec 2026 |
| Stray files in `E:\cloudcost-ai\` (parent of the repo): leftover `data_generator\` folder, `docs\`, `pytest.ini` | Low | Not part of the repo. Clean up after confirming nothing needed is in them; never commit them |
| Course code mismatch CS793 (top sheet) vs PROJ-CS781 (report) | Medium (submission) | User to confirm with guide |
| Report figures (MAE 6.107 etc., 7 flagged days) unverified and will change | Medium | Re-measure in Steps 6-8; do not quote old numbers |
| Report draft wording, references [2] and [3], formulas, signatures | Medium | Step 12 |
| Raw outputs of Step 1 `check_env.py` and exact package versions not recorded | Low | User can paste `requirements.lock.txt` |

## Decisions log

| Decision | Reason |
|----------|--------|
| Plan document is the source of truth | User instruction |
| `ml/` has no web or DB code | Independent development by Sanjib and Shankadeep |
| TensorFlow added only in the LSTM step | Size; Python version support |
| Region/environment on billing rows are labels only (no cost effect) | Keeps the generator simple; resource dataset carries meaningful region/environment analysis |
| 10 spikes, 7 train + 3 test, at least 30 days apart, never in first 45 days | Allows precision/recall on both periods and avoids overlapping 28-day windows |
| Resource `planted_issue` is ground truth for tests only | The recommendation engine must never read it |
| Off-hours rule applies to Compute and Database only | Storage and Networking have no scheduling |
| Generator tests check structure, not exact random values | Stay valid across numpy/pandas versions |
| Unbuilt API endpoints return HTTP 501 with the step number | Honest status; the contract stays fixed while handlers are filled in one at a time |
| API contract changes must be additive; mock JSON in `docs/mock/` is generated from tested schema examples | Frontend can build in parallel without breaking |
| MongoDB: dataset ids are sequential (ds_0001...) from a counters collection; unique index on (dataset_id, date, service); failed saves are rolled back | Predictable ids for demos; no duplicate or half-saved datasets |
| The connection string lives only in the git-ignored `.env`; `check_db.py` never prints it | Security |
| `check_db.py` uses temporary id `ds_dbcheck` and deletes it afterwards | Does not consume real dataset ids or leave data behind |
| Cost summary `n_days` counts calendar days and fills empty days with 0.0 | Continuous series for charts; average is total divided by calendar days |
| Models: `fit(train with target)` / `predict(features without target)`; one-day-ahead task; choices on the validation slice, final refit on train, test scored once | Fair, leak-free evaluation (plan section 6.2) |
| Linear Regression uses one-hot weekday/month (chosen on validation over numeric) | Weekday is not a straight line; validation MAE 3.814 vs 5.245 |
| ARIMA predict() reconstructs earlier actuals from `lag_1` and refuses rows that do not directly follow the training period | Same information as the other models; prevents leakage |
| ARIMA family model chosen on validation (sarima_011_011_7); the report's ARIMA(2,1,2) is kept only as a comparison | Seasonal variants win on validation and test; AIC differences among them are small |
| LSTM: 14-day window, one LSTM layer plus one-hot weekday/month, scaling on train only, early stopping on the last 15% of samples, seed 42, deterministic ops, size (16 or 32) chosen on validation | Same information as the other models; leak-free; repeatable |
| Backend work (7C, 7D, 8, 9) paused after 7B; frontend started early at the user's instruction | User changed the order; scope unchanged; backend resumes only when the user says so |
| Frontend: React + Vite (plain JavaScript), Recharts for charts, Oxlint, dark navy theme; all backend calls only through `frontend/src/api/client.js`; base URL http://localhost:8000 (`VITE_API_URL`) | Matches the plan and the CORS setting; simple for a first React project |
| Screens without a backend endpoint (Forecast, Anomalies, Recommendations) show "not available yet" placeholders with no numbers | Honest demo; no fake data can be mistaken for results |
| The success test of Upload used the full raw file (not the 90-day sample) | Same data as ds_0001, so other screens keep the same numbers; the sample would have made the latest dataset only 90 days |
| Frontend follows the user's page plan `CloudCost_AI___Website_Pages_Plan.xlsx` in its phase order; pages needing new backend endpoints or accounts/payments (Phases 3 to 5) wait for explicit confirmation | The user's instruction; the approved Development Plan covers only the six screens |
| Frontend before backend, for Phase 1 only (finished endpoints); Phase 2 screens are built against the real backend responses | Avoids testing screens against illustrative mock data |
| Landing, Login and Register pages are built as pages only; the view is kept in the URL hash (#landing, #login, #register, #app); no fake login and no backend account system until the user explicitly confirms that scope | The user asked for the pages; real accounts are new backend scope |
| Real accounts (login, register) are built because the user explicitly decided so on 20 Dec 2026, although beyond the approved Development Plan; passwords only as Argon2id hashes, JWT HS256 60 minutes, secret only in `.env`, token in `sessionStorage`; no emails, plans or payments yet | The user's decision; keeps secrets out of the repository |
| Final forecasting model is chosen after rolling-origin backtesting (7C) and LSTM (7B), by validation/backtest scores, never by the best single test score | One validation split is too noisy (LR 3.814 vs SARIMA 3.948 on validation, but SARIMA better on test) |
| Upload accepts only .csv, validates fully, stores nothing when invalid, keeps only the base file name | Security and data quality |
| Missing days in uploaded billing data are a validation ERROR (no auto-fill) | Forecasting needs a continuous daily series; silent interpolation would alter data |
| Validation slice = last 15% of the training part; tune on fit/validation, refit on train, test once | Keeps the test set untouched (plan section 6.2) |
| Stationarity tests and ACF/PACF use the training period only | No peeking at the test period when choosing ARIMA settings |

## Team ownership (suggested in plan)

| Member | Main area |
|--------|-----------|
| Shankadeep Dey | Coordination, backend, integration, deployment |
| Sanjib Ruj | Forecasting and anomaly models |
| Isha Dutta | React dashboard |
| Shivani Kumari Shaw | Data generator, analysis, recommendations, testing, report |