# Data Schema (the contract between generator, ML, backend and frontend)

All data is **synthetic**. Currency: simulated USD. Regenerate with:
`python -m data_generator.generate_all` (seed 20261213).

## Billing: `data/raw/synthetic_cloud_billing_dataset.csv`
2,920 rows = 730 days (2024-01-01 to 2025-12-30) x 4 services. One row per (date, service).

| Column | Type | Meaning |
|---|---|---|
| date | ISO string YYYY-MM-DD | Calendar day |
| service | Compute / Storage / Database / Networking | Service group |
| usage_units | float | Illustrative usage (arbitrary unit) |
| cost_usd | float, > 0 | Simulated daily cost |
| region | us-east-1 / us-west-2 / eu-west-1 | Dominant region label for that service-day |
| environment | production / staging / development | Dominant environment label for that service-day |
| dataset_type | string | Always `synthetic_simulation` |
| is_injected_anomaly | bool | Ground truth: this service-day has an injected spike |

Notes:
- Each service has its own base, trend, weekly pattern, yearly cycle and noise.
- 10 injected spikes (cost x1.8 to x3.2 for one service on one day): Compute 3, Database 3, Storage 2, Networking 2. Seven are in the training period, three in the test period (from 2025-08-08). They are at least 30 days apart and never in the first 45 days.
- A spike on a small service (e.g. Networking) may be invisible in the daily total, which is why detection also runs per service.
- `region` and `environment` are labels only; they do not change the cost. Meaningful region/environment analysis uses the resource dataset.
- Ingestion contract: the upload endpoint must accept these exact columns. `is_injected_anomaly` is optional for uploaded files and is used only for evaluation.

## Resources: `data/raw/synthetic_cloud_resources.csv`
60 rows, one per resource.

| Column | Type | Meaning |
|---|---|---|
| resource_id | string | `res-0001` ... `res-0060` |
| service | string | Compute / Database / Storage / Networking |
| resource_type | string | vm / db_instance / volume / load_balancer |
| size | string | small, medium, large, xlarge; 100GB, 500GB, 1000GB; standard |
| environment | string | production / staging / development |
| region | string | As above |
| avg_cpu_pct, p95_cpu_pct, peak_cpu_pct | float or empty | CPU over the observation window. **Empty for Storage and Networking.** |
| observation_days | int | 14 |
| hours_running_per_week | int | 168 = all week |
| attached | bool | False = unattached storage volume |
| monthly_cost_usd | float | Simulated monthly cost |
| planted_issue | string | Ground truth for testing: none / idle / oversized / spiky_load / offhours / unattached_storage. **The recommendation engine must never read this column.** |
| dataset_type | string | `synthetic_simulation` |

Rule definitions used by the generator (plan section 7, starting points):
- idle: peak CPU < 5% | oversized: p95 CPU < 30% (and not idle) | spiky_load: peak minus average CPU >= 55 points (auto-scaling candidate)
- offhours: Compute/Database, non-production, 168 hours per week | unattached_storage: attached = False
- The off-hours rule applies only to Compute and Database.