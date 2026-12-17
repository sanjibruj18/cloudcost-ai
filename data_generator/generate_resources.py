"""Generates the resource-level synthetic dataset (60 resources).

Each resource has CPU statistics over a 14-day window, running hours, an
attached/unattached flag and a monthly cost. A ``planted_issue`` label records
the ground truth so the recommendation engine can be scored later.
The recommendation engine must NOT read ``planted_issue``; it is for testing only.
"""
import numpy as np
import pandas as pd

from data_generator.config import (
    DATASET_TYPE,
    ENVIRONMENTS,
    REGION_WEIGHTS,
    REGIONS,
    RESOURCE_COLUMNS,
    SEED,
)

OBSERVATION_DAYS = 14

# (service, resource_type, profile, how many)
PROFILES = [
    ("Compute", "vm", "healthy", 16),
    ("Compute", "vm", "idle", 4),
    ("Compute", "vm", "oversized", 5),
    ("Compute", "vm", "spiky_load", 3),
    ("Compute", "vm", "offhours", 2),
    ("Database", "db_instance", "healthy", 6),
    ("Database", "db_instance", "idle", 1),
    ("Database", "db_instance", "oversized", 3),
    ("Storage", "volume", "healthy", 11),
    ("Storage", "volume", "unattached_storage", 4),
    ("Networking", "load_balancer", "healthy", 5),
]

COMPUTE_PRICES = {"small": 30, "medium": 60, "large": 120, "xlarge": 240}
DB_PRICES = {"medium": 90, "large": 180, "xlarge": 360}
VOLUME_PRICES = {"100GB": 10, "500GB": 45, "1000GB": 90}

SIZE_OPTIONS = {
    ("Compute", "healthy"): (["small", "medium", "large"], [0.3, 0.4, 0.3]),
    ("Compute", "idle"): (["small", "medium", "large"], [0.3, 0.4, 0.3]),
    ("Compute", "oversized"): (["large", "xlarge"], [0.5, 0.5]),
    ("Compute", "spiky_load"): (["medium", "large"], [0.5, 0.5]),
    ("Compute", "offhours"): (["medium", "large"], [0.5, 0.5]),
    ("Database", "healthy"): (["medium", "large"], [0.5, 0.5]),
    ("Database", "idle"): (["medium", "large"], [0.5, 0.5]),
    ("Database", "oversized"): (["large", "xlarge"], [0.5, 0.5]),
}


def _cpu_stats(rng, profile):
    """Return (avg, p95, peak) CPU percentages for a profile."""
    u = rng.uniform
    if profile in ("healthy", "offhours"):
        avg = u(40, 65)
        peak = min(avg + u(10, 30), 99.0)
        p95 = avg + (peak - avg) * u(0.5, 0.8)
    elif profile == "idle":
        avg = u(0.4, 2.0)
        peak = u(2.0, 4.5)
        p95 = avg + (peak - avg) * u(0.5, 0.8)
    elif profile == "oversized":
        avg = u(6, 16)
        p95 = u(max(avg + 3, 14), 27)
        peak = u(p95 + 3, 45)
    elif profile == "spiky_load":
        avg = u(15, 28)
        peak = u(88, 100)
        p95 = u(40, 60)
    else:
        raise ValueError(f"Unknown profile: {profile}")
    return round(avg, 1), round(p95, 1), round(peak, 1)


def _make_resource(rng, service, resource_type, profile):
    # Environment
    if service == "Networking":
        environment = "production"
    elif profile == "offhours":
        environment = str(rng.choice(["staging", "development"]))
    elif service == "Storage":
        environment = str(rng.choice(ENVIRONMENTS, p=[0.8, 0.1, 0.1]))
    else:
        environment = str(rng.choice(ENVIRONMENTS, p=[0.7, 0.15, 0.15]))
    region = str(rng.choice(REGIONS, p=REGION_WEIGHTS))

    # Hours running per week: non-production resources are normally scheduled
    # (40-60 h) unless they are the planted "offhours" problem (168 h).
    scheduled = (
        service in ("Compute", "Database")
        and environment != "production"
        and profile != "offhours"
    )
    hours = int(rng.integers(40, 61)) if scheduled else 168

    # CPU only exists for Compute and Database
    if service in ("Compute", "Database"):
        avg, p95, peak = _cpu_stats(rng, profile)
    else:
        avg = p95 = peak = np.nan

    # Size and monthly cost
    if service == "Compute":
        options, probs = SIZE_OPTIONS[(service, profile)]
        size = str(rng.choice(options, p=probs))
        cost = COMPUTE_PRICES[size] * hours / 168 * rng.uniform(0.95, 1.05)
    elif service == "Database":
        options, probs = SIZE_OPTIONS[(service, profile)]
        size = str(rng.choice(options, p=probs))
        cost = DB_PRICES[size] * hours / 168 * rng.uniform(0.95, 1.05)
    elif service == "Storage":
        size = str(rng.choice(list(VOLUME_PRICES), p=[0.4, 0.4, 0.2]))
        cost = VOLUME_PRICES[size] * rng.uniform(0.95, 1.05)
    else:
        size = "standard"
        cost = rng.uniform(18, 25)

    return {
        "service": service,
        "resource_type": resource_type,
        "size": size,
        "environment": environment,
        "region": region,
        "avg_cpu_pct": avg,
        "p95_cpu_pct": p95,
        "peak_cpu_pct": peak,
        "observation_days": OBSERVATION_DAYS,
        "hours_running_per_week": hours,
        "attached": profile != "unattached_storage",
        "monthly_cost_usd": round(float(cost), 2),
        "planted_issue": "none" if profile == "healthy" else profile,
        "dataset_type": DATASET_TYPE,
    }


def generate_resources(seed: int = SEED) -> pd.DataFrame:
    """Build the resource DataFrame. Uses seed+1 so it is independent of billing."""
    rng = np.random.default_rng(seed + 1)
    rows = []
    for service, resource_type, profile, count in PROFILES:
        for _ in range(count):
            rows.append(_make_resource(rng, service, resource_type, profile))

    order = rng.permutation(len(rows))
    rows = [rows[i] for i in order]
    for number, row in enumerate(rows, start=1):
        row["resource_id"] = f"res-{number:04d}"
    return pd.DataFrame(rows)[RESOURCE_COLUMNS]


if __name__ == "__main__":
    out = generate_resources()
    print(out.head(8).to_string(index=False))
    print(f"rows={len(out)}")