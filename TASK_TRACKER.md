# TASK_TRACKER.md

Project: AI-Powered Cloud Cost Optimization & Forecasting Platform (CSE/26/GROUP/02)
Last updated: 17 December 2026 (after Step 2)

Status legend: DONE = built and verified by the user on their machine | IN PROGRESS | NOT STARTED.
Only mark DONE when the user has run it and shown the output.

## Roadmap status

| # | Step | Plan week | Status | Verification evidence |
|---|------|-----------|--------|-----------------------|
| 1 | Environment setup, repo, folder skeleton | W1 | DONE | User confirmed all commands ran; raw `check_env.py` output not shared |
| 2 | Data generator (billing + resources) | W1 | DONE | `generate_all` output matched reference; `pytest`: 18 passed; line counts 2921 and 61; identical SHA-256 on two runs |
| 3 | Preprocessing and exploratory analysis | W1-2 | NOT STARTED (next) | |
| 4 | FastAPI skeleton, health check, API contract in `docs/` | W1-2 | NOT STARTED | |
| 5 | MongoDB Atlas connection, upload and validation endpoint | W2 | NOT STARTED | |
| 6 | Seasonal-naive and Linear Regression, fair evaluation | W2 | NOT STARTED | |
| 7 | ARIMA/SARIMA and LSTM (add TensorFlow), same test set, 7/30-day horizons | W3 | NOT STARTED | |
| 8 | Anomaly detection (28-day rule, MAD, per-service, precision/recall) | W3 | NOT STARTED | |
| 9 | Resource recommendation engine | W4 | NOT STARTED | |
| 10 | React frontend (6 screens, review workflow) | W2-4 | NOT STARTED | |
| 11 | Testing, Docker, GitHub Actions, deployment | W5 | NOT STARTED | |
| 12 | Report updates, slides, viva rehearsal | W6 | NOT STARTED | |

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
| 13 `Pandas4Warning` messages: `dayofweek` and `dayofyear` are deprecated | Low (tests pass) | Replace with `day_of_week` / `day_of_year` in `generate_billing.py` (lines ~100-101) and `tests/test_generator.py` (line ~94) at the start of Step 3, then re-run pytest |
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

## Team ownership (suggested in plan)

| Member | Main area |
|--------|-----------|
| Shankadeep Dey | Coordination, backend, integration, deployment |
| Sanjib Ruj | Forecasting and anomaly models |
| Isha Dutta | React dashboard |
| Shivani Kumari Shaw | Data generator, analysis, recommendations, testing, report |