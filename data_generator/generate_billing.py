"""Generates the daily, service-level synthetic billing dataset.

One row per (date, service): 730 days x 4 services = 2,920 rows.
Each service has its own base cost, trend, weekly pattern, yearly cycle and
noise level. Ten service-level cost spikes are injected and labelled with
``is_injected_anomaly`` so anomaly detection can later be scored with
precision and recall.
"""
import numpy as np
import pandas as pd

from data_generator.config import (
    BILLING_COLUMNS,
    DATASET_TYPE,
    END_DATE,
    ENVIRONMENTS,
    REGION_WEIGHTS,
    REGIONS,
    SEED,
    SERVICES,
    START_DATE,
)

# Weekly lists are indexed Monday=0 ... Sunday=6.
SERVICE_PARAMS = {
    "Compute": {
        "base": 55.0, "trend": 0.0004,
        "weekly": [1.06, 1.07, 1.06, 1.05, 1.03, 0.80, 0.78],
        "annual_amp": 0.06, "annual_phase": 0.5, "noise": 0.05,
        "unit_price": 0.75, "env_weights": [0.60, 0.20, 0.20],
    },
    "Storage": {
        "base": 22.0, "trend": 0.0009,
        "weekly": [1.00, 1.00, 1.00, 1.00, 1.00, 0.99, 0.99],
        "annual_amp": 0.02, "annual_phase": 1.2, "noise": 0.02,
        "unit_price": 0.76, "env_weights": [0.75, 0.15, 0.10],
    },
    "Database": {
        "base": 22.0, "trend": 0.0003,
        "weekly": [1.05, 1.06, 1.05, 1.05, 1.02, 0.88, 0.86],
        "annual_amp": 0.04, "annual_phase": 2.0, "noise": 0.04,
        "unit_price": 1.25, "env_weights": [0.70, 0.20, 0.10],
    },
    "Networking": {
        "base": 9.0, "trend": 0.0005,
        "weekly": [1.05, 1.06, 1.05, 1.04, 1.02, 0.85, 0.83],
        "annual_amp": 0.08, "annual_phase": 3.0, "noise": 0.08,
        "unit_price": 0.78, "env_weights": [0.65, 0.20, 0.15],
    },
}

# Injected spikes per service: (count in training period, count in test period).
SPIKE_PLAN = {
    "Compute": (2, 1),
    "Storage": (1, 1),
    "Database": (2, 1),
    "Networking": (2, 0),
}
SPIKE_MULTIPLIER_RANGE = (1.8, 3.2)
MIN_SPIKE_DAY = 45        # leave room for a 28-day rolling window
MIN_GAP_DAYS = 30         # spikes never fall inside each other's 28-day window
TEST_START_INDEX = 585    # day index of 2025-08-08, the start of the 20% test set


def _sample_day(rng, low, high, taken):
    """Pick a day index in [low, high] at least MIN_GAP_DAYS from all taken days."""
    for _ in range(1000):
        day = int(rng.integers(low, high + 1))
        if all(abs(day - t) >= MIN_GAP_DAYS for t in taken):
            return day
    raise RuntimeError("Could not place a spike; widen the window or lower MIN_GAP_DAYS.")


def _plan_spikes(rng, n_days):
    """Return a sorted list of (day_index, service, multiplier)."""
    taken, plan = [], []
    windows = {
        "train": (MIN_SPIKE_DAY, TEST_START_INDEX - 1),
        "test": (TEST_START_INDEX, n_days - 1),
    }
    for period, (low, high) in windows.items():
        services = []
        for service, (n_train, n_test) in SPIKE_PLAN.items():
            services += [service] * (n_train if period == "train" else n_test)
        rng.shuffle(services)
        for service in services:
            day = _sample_day(rng, low, high, taken)
            taken.append(day)
            multiplier = round(float(rng.uniform(*SPIKE_MULTIPLIER_RANGE)), 2)
            plan.append((day, service, multiplier))
    return sorted(plan)


def generate_billing(seed: int = SEED) -> pd.DataFrame:
    """Build the billing DataFrame. Same seed -> identical output."""
    rng = np.random.default_rng(seed)
    dates = pd.date_range(START_DATE, END_DATE, freq="D")
    n = len(dates)
    day_index = np.arange(n)
    weekday = dates.day_of_week.to_numpy()
    day_of_year = dates.day_of_year.to_numpy()
    date_strings = dates.strftime("%Y-%m-%d")

    spikes = _plan_spikes(rng, n)

    frames = []
    for service in SERVICES:
        p = SERVICE_PARAMS[service]
        weekly = np.array(p["weekly"])[weekday]
        annual = 1 + p["annual_amp"] * np.sin(2 * np.pi * day_of_year / 365.25 + p["annual_phase"])
        trend = 1 + p["trend"] * day_index
        noise = 1 + rng.normal(0, p["noise"], n)
        cost = p["base"] * trend * weekly * annual * noise

        flagged = np.zeros(n, dtype=bool)
        for day, spike_service, multiplier in spikes:
            if spike_service == service:
                cost[day] *= multiplier
                flagged[day] = True

        cost = np.clip(cost, 0.01, None)
        usage = cost / p["unit_price"] * (1 + rng.normal(0, 0.03, n))
        region = rng.choice(REGIONS, size=n, p=REGION_WEIGHTS)
        environment = rng.choice(ENVIRONMENTS, size=n, p=p["env_weights"])

        frames.append(pd.DataFrame({
            "date": date_strings,
            "service": service,
            "usage_units": np.round(usage, 3),
            "cost_usd": np.round(cost, 2),
            "region": region,
            "environment": environment,
            "dataset_type": DATASET_TYPE,
            "is_injected_anomaly": flagged,
        }))

    df = pd.concat(frames, ignore_index=True)
    # Stable sort keeps the service order (Compute, Storage, Database, Networking) within a date.
    df = df.sort_values("date", kind="stable").reset_index(drop=True)
    return df[BILLING_COLUMNS]


if __name__ == "__main__":
    out = generate_billing()
    print(out.head(8).to_string(index=False))
    print(f"rows={len(out)}")
