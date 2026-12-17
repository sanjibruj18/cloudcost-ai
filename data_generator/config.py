"""Shared constants for the synthetic data generator.

Change values here only on purpose: the report's numbers depend on them.
"""
from datetime import date
from pathlib import Path

# ---- Paths ----------------------------------------------------------------
ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
SAMPLE_DIR = ROOT / "data" / "sample"

BILLING_FILENAME = "synthetic_cloud_billing_dataset.csv"
RESOURCES_FILENAME = "synthetic_cloud_resources.csv"
BILLING_SAMPLE_FILENAME = "billing_sample.csv"
RESOURCES_SAMPLE_FILENAME = "resources_sample.csv"

# ---- Reproducibility and date range (kept exactly as in the report) --------
SEED = 20261213
START_DATE = date(2024, 1, 1)
END_DATE = date(2025, 12, 30)
N_DAYS = (END_DATE - START_DATE).days + 1  # 730

# ---- Categories -------------------------------------------------------------
SERVICES = ["Compute", "Storage", "Database", "Networking"]
REGIONS = ["us-east-1", "us-west-2", "eu-west-1"]
REGION_WEIGHTS = [0.5, 0.3, 0.2]
ENVIRONMENTS = ["production", "staging", "development"]
DATASET_TYPE = "synthetic_simulation"

# ---- Column order (this is the data contract; see docs/data_schema.md) -----
BILLING_COLUMNS = [
    "date",
    "service",
    "usage_units",
    "cost_usd",
    "region",
    "environment",
    "dataset_type",
    "is_injected_anomaly",
]

RESOURCE_COLUMNS = [
    "resource_id",
    "service",
    "resource_type",
    "size",
    "environment",
    "region",
    "avg_cpu_pct",
    "p95_cpu_pct",
    "peak_cpu_pct",
    "observation_days",
    "hours_running_per_week",
    "attached",
    "monthly_cost_usd",
    "planted_issue",
    "dataset_type",
]