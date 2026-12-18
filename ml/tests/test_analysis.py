"""Tests for ml.analysis: statistics, stationarity tests and figure generation."""
import numpy as np
import pandas as pd
import pytest

from data_generator.generate_billing import generate_billing
from ml.analysis.eda import FIGURE_FILES, run_eda
from ml.analysis.stats import (
    adf_test,
    monthly_profile,
    service_summary,
    stationarity_table,
    weekday_profile,
)
from ml.preprocessing.aggregation import daily_total
from ml.preprocessing.features import make_features
from ml.preprocessing.split import chronological_split
from ml.preprocessing.validation import clean_billing


@pytest.fixture(scope="module")
def billing():
    return clean_billing(generate_billing())


@pytest.fixture(scope="module")
def daily(billing):
    return daily_total(billing)


def test_weekday_profile(daily):
    p = weekday_profile(daily)
    assert list(p["weekday"]) == ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    assert len(p) == 7
    weekdays = p["ratio_to_overall"].iloc[:5]
    weekend = p["ratio_to_overall"].iloc[5:]
    assert weekdays.min() > weekend.max()          # weekends are cheaper
    assert (weekend < 1).all()


def test_monthly_profile(daily):
    m = monthly_profile(daily)
    assert list(m.index) == list(range(1, 13))
    assert list(m.columns) == [2024, 2025]
    assert not m.isna().any().any()
    assert (m[2025] > m[2024]).all()               # costs grow year over year


def test_service_summary(billing):
    s = service_summary(billing)
    assert len(s) == 4
    assert s["share_pct"].sum() == pytest.approx(100.0)
    assert s["total_cost_usd"].sum() == pytest.approx(billing["cost_usd"].sum())
    assert s["service"].iloc[0] == "Compute"       # sorted by total, biggest first
    growth = s.set_index("service")["growth_pct"]
    assert growth["Storage"] > growth["Compute"]   # services have different trends


def test_adf_detects_random_walk_and_white_noise():
    rng = np.random.default_rng(0)
    noise = rng.normal(size=500)
    walk = np.cumsum(noise)
    assert adf_test(noise)["is_stationary"] is True
    assert adf_test(walk)["is_stationary"] is False
    result = adf_test(noise)
    assert set(result) == {
        "adf_statistic", "p_value", "used_lag", "n_obs", "critical_5pct", "is_stationary",
    }


def test_stationarity_table_supports_differencing(daily):
    train = chronological_split(make_features(daily)).train["cost_usd"]
    table = stationarity_table(train).set_index("series")
    assert len(table) == 4
    assert bool(table.loc["level", "is_stationary"]) is False
    assert bool(table.loc["first difference (d=1)", "is_stationary"]) is True


def test_run_eda_writes_figures_and_summary(billing, tmp_path):
    result = run_eda(billing, tmp_path / "figs")
    assert set(result["figures"]) == set(FIGURE_FILES)
    for path in result["figures"].values():
        assert path.exists() and path.stat().st_size > 5_000
    summary = result["summary_path"].read_text(encoding="utf-8")
    assert "ADF stationarity test" in summary
    assert "Cost by service" in summary


def test_run_eda_works_without_anomaly_labels(billing, tmp_path):
    unlabelled = billing.drop(columns=["is_injected_anomaly"])
    result = run_eda(unlabelled, tmp_path / "figs2")
    assert result["figures"]["daily_trend"].exists()