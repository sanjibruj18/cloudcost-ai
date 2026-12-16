# AI-Powered Cloud Cost Optimization & Forecasting Platform

CSE/26/GROUP/02, Asansol Engineering College.
Team: Shankadeep Dey (Leader), Sanjib Ruj, Isha Dutta, Shivani Kumari Shaw.
Guide: Pranabes Gangopadhyay.

## Setup

```bash
python -m venv .venv
# Windows: .\.venv\Scripts\Activate.ps1      macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
python scripts/check_env.py
```

## Layout

- `data_generator/`: synthetic billing and resource data
- `ml/`: preprocessing, forecasting, anomaly detection, recommendations
- `backend/`: FastAPI service
- `frontend/`: React dashboard (added later)
- `docs/`: API contract and data schema

Data in this project is simulated. No real cloud account is used.