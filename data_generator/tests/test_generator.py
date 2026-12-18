"""Tests for the synthetic data generator.

These check structure and rules, not exact random values, so they keep passing
across library versions.
"""
import numpy as np
import pandas as pd
import pytest

from data_generator.config import BILLING_COLUMNS, RESOURCE_COLUMNS, SERVICES
from data_generator.generate_all import run
from data_generator.generate_billing import MIN_SPIKE_DAY, generate_billing
from data_generator.generate_resources import generate_resources

TEST_PERIOD_START = "2025-08-08"


@pytest.fixture(scope="module")
def billing():
    return generate_billing()


@pytest.fixture(scope="module")
def resources():
    return generate_resources()


# ---------------------------------------------------------------- billing ----
def test_billing_columns_and_size(billing):
    assert list(billing.columns) == BILLING_COLUMNS
    assert len(billing) == 2920
    assert billing["date"].nunique() == 730


def test_billing_date_range(billing):
    assert billing["date"].min() == "2024-01-01"
    assert billing["date"].max() == "2025-12-30"
    all_days = pd.date_range("2024-01-01", "2025-12-30", freq="D").strftime("%Y-%m-%d")
    assert set(billing["date"]) == set(all_days)  # no missing days


def test_billing_one_row_per_date_and_service(billing):
    assert not billing.duplicated(["date", "service"]).any()
    assert set(billing["service"]) == set(SERVICES)
    assert (billing.groupby("service").size() == 730).all()


def test_billing_values_are_valid(billing):
    assert not billing.isnull().any().any()
    assert (billing["cost_usd"] > 0).all()
    assert (billing["usage_units"] > 0).all()
    assert (billing["dataset_type"] == "synthetic_simulation").all()


def test_regions_and_environments_vary_within_a_day(billing):
    per_day_regions = billing.groupby("date")["region"].nunique()
    per_day_envs = billing.groupby("date")["environment"].nunique()
    assert (per_day_regions > 1).mean() > 0.3
    assert (per_day_envs > 1).mean() > 0.3


def test_injected_anomalies_count_and_placement(billing):
    spikes = billing[billing["is_injected_anomaly"]]
    assert len(spikes) == 10
    assert spikes["service"].value_counts().to_dict() == {
        "Compute": 3, "Database": 3, "Storage": 2, "Networking": 2,
    }
    day_index = (pd.to_datetime(spikes["date"]) - pd.Timestamp("2024-01-01")).dt.days
    assert (day_index >= MIN_SPIKE_DAY).all()
    assert (spikes["date"] >= TEST_PERIOD_START).sum() == 3
    # spikes are at least 30 days apart
    assert (np.diff(np.sort(day_index.to_numpy())) >= 30).all()


def test_injected_spikes_are_visibly_higher(billing):
    for row in billing[billing["is_injected_anomaly"]].itertuples():
        history = billing[
            (billing["service"] == row.service)
            & (billing["date"] < row.date)
            & (~billing["is_injected_anomaly"])
        ].tail(14)
        assert row.cost_usd > 1.2 * history["cost_usd"].mean()


def test_each_service_has_its_own_pattern(billing):
    pivot = billing.pivot(index="date", columns="service", values="cost_usd")
    shares = pivot.div(pivot.sum(axis=1), axis=0)
    # Shares are not near-fixed (the problem found in the old report).
    assert shares["Storage"].std() > 0.005
    # Storage grows faster than Compute over the two years.
    first, last = pivot.iloc[:60].mean(), pivot.iloc[-60:].mean()
    assert last["Storage"] / first["Storage"] > last["Compute"] / first["Compute"]
    # Compute has a weekday/weekend pattern.
    dow = pd.to_datetime(pivot.index).day_of_week
    assert pivot["Compute"][dow < 5].mean() > pivot["Compute"][dow >= 5].mean()


def test_billing_is_deterministic_and_seed_sensitive():
    pd.testing.assert_frame_equal(generate_billing(), generate_billing())
    assert not generate_billing(seed=1).equals(generate_billing(seed=2))


# -------------------------------------------------------------- resources ----
def test_resource_columns_and_ids(resources):
    assert list(resources.columns) == RESOURCE_COLUMNS
    assert len(resources) == 60
    assert resources["resource_id"].is_unique


def test_resource_issue_counts(resources):
    assert resources["planted_issue"].value_counts().to_dict() == {
        "none": 38, "oversized": 8, "idle": 5,
        "unattached_storage": 4, "spiky_load": 3, "offhours": 2,
    }


def test_cpu_only_for_compute_and_database(resources):
    has_cpu = resources["service"].isin(["Compute", "Database"])
    assert resources.loc[has_cpu, ["avg_cpu_pct", "p95_cpu_pct", "peak_cpu_pct"]].notna().all().all()
    assert resources.loc[~has_cpu, ["avg_cpu_pct", "p95_cpu_pct", "peak_cpu_pct"]].isna().all().all()


def test_cpu_ordering_and_ranges(resources):
    cpu = resources.dropna(subset=["avg_cpu_pct"])
    assert (cpu["avg_cpu_pct"] <= cpu["p95_cpu_pct"]).all()
    assert (cpu["p95_cpu_pct"] <= cpu["peak_cpu_pct"]).all()
    assert (cpu["peak_cpu_pct"] <= 100).all()
    assert (cpu["avg_cpu_pct"] >= 0).all()


def test_planted_issues_are_separable_by_plan_rules(resources):
    cpu = resources.dropna(subset=["avg_cpu_pct"]).copy()
    cpu["gap"] = cpu["peak_cpu_pct"] - cpu["avg_cpu_pct"]
    idle = cpu[cpu["planted_issue"] == "idle"]
    oversized = cpu[cpu["planted_issue"] == "oversized"]
    spiky = cpu[cpu["planted_issue"] == "spiky_load"]
    normal = cpu[cpu["planted_issue"].isin(["none", "offhours"])]

    assert (idle["peak_cpu_pct"] < 5).all()
    assert (oversized["p95_cpu_pct"] < 30).all() and (oversized["peak_cpu_pct"] >= 5).all()
    assert (spiky["gap"] >= 55).all() and (spiky["p95_cpu_pct"] >= 30).all()
    # normal resources never look idle, oversized or spiky
    assert (normal["peak_cpu_pct"] >= 5).all()
    assert (normal["p95_cpu_pct"] >= 30).all()
    assert (normal["gap"] < 50).all()
    assert (oversized["gap"] < 50).all()


def test_offhours_rule_is_unambiguous(resources):
    compute_db = resources[resources["service"].isin(["Compute", "Database"])]
    all_week_nonprod = compute_db[
        (compute_db["environment"] != "production") & (compute_db["hours_running_per_week"] >= 168)
    ]
    assert set(all_week_nonprod["planted_issue"]) == {"offhours"}
    assert len(all_week_nonprod) == 2


def test_unattached_storage(resources):
    unattached = resources[~resources["attached"]]
    assert len(unattached) == 4
    assert set(unattached["planted_issue"]) == {"unattached_storage"}
    assert set(unattached["service"]) == {"Storage"}


def test_resources_are_deterministic():
    pd.testing.assert_frame_equal(generate_resources(), generate_resources())


# ------------------------------------------------------------ entry point ----
def test_run_writes_files_and_roundtrips(tmp_path):
    result = run(raw_dir=tmp_path / "raw", sample_dir=tmp_path / "sample")
    for path in result["paths"].values():
        assert path.exists()
    reread = pd.read_csv(result["paths"]["billing"])
    assert list(reread.columns) == BILLING_COLUMNS
    assert len(reread) == 2920
    assert len(pd.read_csv(result["paths"]["billing_sample"])) == 360
    assert len(pd.read_csv(result["paths"]["resources"])) == 60
