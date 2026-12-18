"""Tests for ml.preprocessing: validation, loading, aggregation, features, split."""
import io

import numpy as np
import pandas as pd
import pytest

from data_generator.generate_billing import generate_billing
from ml.preprocessing.aggregation import daily_anomaly_flags, daily_by_service, daily_total
from ml.preprocessing.features import FEATURE_COLUMNS, make_features
from ml.preprocessing.split import chronological_split
from ml.preprocessing.validation import (
    BillingValidationError,
    clean_billing,
    load_billing,
    validate_billing,
)


@pytest.fixture(scope="module")
def raw():
    return generate_billing()          # date is still a string, like an uploaded CSV


@pytest.fixture(scope="module")
def billing(raw):
    return clean_billing(raw)


@pytest.fixture(scope="module")
def daily(billing):
    return daily_total(billing)


@pytest.fixture(scope="module")
def features(daily):
    return make_features(daily)


def _errors(df):
    report = validate_billing(df)
    return report, " | ".join(report.errors)


# ------------------------------------------------------------- validation ----
def test_generated_data_is_valid(raw):
    report = validate_billing(raw)
    assert report.is_valid, report.errors
    assert report.errors == []
    assert report.stats["row_count"] == 2920
    assert report.stats["n_days"] == 730
    assert report.stats["n_services"] == 4
    assert report.stats["date_min"] == "2024-01-01"
    assert report.stats["date_max"] == "2025-12-30"
    assert report.stats["missing_days"] == 0
    assert report.stats["duplicate_rows"] == 0


def test_optional_columns_are_not_required(raw):
    minimal = raw.drop(columns=["dataset_type", "is_injected_anomaly"])
    assert validate_billing(minimal).is_valid


def test_empty_dataframe_is_rejected():
    report = validate_billing(pd.DataFrame())
    assert not report.is_valid
    assert "no data rows" in report.errors[0]


def test_missing_column_is_reported(raw):
    report, text = _errors(raw.drop(columns=["cost_usd"]))
    assert not report.is_valid
    assert "cost_usd" in text


def test_invalid_date_is_reported(raw):
    bad = raw.copy()
    bad.loc[3, "date"] = "not-a-date"
    report, text = _errors(bad)
    assert not report.is_valid
    assert "invalid date" in text and "Rows: 5" in text   # index 3 -> spreadsheet row 5


def test_non_numeric_cost_is_reported(raw):
    bad = raw.copy()
    bad["cost_usd"] = bad["cost_usd"].astype(object)
    bad.loc[10, "cost_usd"] = "abc"
    report, text = _errors(bad)
    assert not report.is_valid and "non-numeric 'cost_usd'" in text


def test_negative_cost_is_reported(raw):
    bad = raw.copy()
    bad.loc[0, "cost_usd"] = -5.0
    report, text = _errors(bad)
    assert not report.is_valid and "negative 'cost_usd'" in text


def test_missing_service_is_reported(raw):
    bad = raw.copy()
    bad.loc[0, "service"] = None
    report, text = _errors(bad)
    assert not report.is_valid and "missing 'service'" in text


def test_duplicate_date_service_is_reported(raw):
    bad = pd.concat([raw, raw.iloc[[0]]], ignore_index=True)
    report, text = _errors(bad)
    assert not report.is_valid
    assert "duplicate" in text and report.stats["duplicate_rows"] == 1


def test_missing_day_is_reported(raw):
    bad = raw[raw["date"] != "2024-02-03"]
    report, text = _errors(bad)
    assert not report.is_valid
    assert "2024-02-03" in text and report.stats["missing_days"] == 1


def test_too_few_days_is_rejected(raw):
    short = raw[raw["date"] <= "2024-01-10"]
    report, text = _errors(short)
    assert not report.is_valid and "at least 30" in text


def test_zero_cost_gives_warning_not_error(raw):
    data = raw.copy()
    data.loc[0, "cost_usd"] = 0.0
    report = validate_billing(data)
    assert report.is_valid
    assert any("WAPE" in w for w in report.warnings)


def test_service_with_missing_days_gives_warning(raw):
    data = raw[~((raw["service"] == "Storage") & (raw["date"] == "2024-03-01"))]
    report = validate_billing(data)
    assert report.is_valid
    assert any("Storage" in w for w in report.warnings)


def test_invalid_anomaly_flag_values_are_rejected(raw):
    bad = raw.copy()
    bad["is_injected_anomaly"] = bad["is_injected_anomaly"].astype(object)
    bad.loc[0, "is_injected_anomaly"] = "maybe"
    report, text = _errors(bad)
    assert not report.is_valid and "is_injected_anomaly" in text


def test_validation_does_not_modify_input(raw):
    before = raw.copy(deep=True)
    validate_billing(raw)
    pd.testing.assert_frame_equal(raw, before)


def test_report_to_dict(raw):
    d = validate_billing(raw).to_dict()
    assert d["is_valid"] is True
    assert set(d) == {"is_valid", "errors", "warnings", "stats"}


# --------------------------------------------------------- cleaning/loading ----
def test_clean_billing_types_and_order(billing):
    assert pd.api.types.is_datetime64_any_dtype(billing["date"])
    assert billing["cost_usd"].dtype == float
    assert billing["is_injected_anomaly"].dtype == bool
    assert billing["date"].is_monotonic_increasing
    assert len(billing) == 2920


def test_load_billing_from_path(tmp_path, raw):
    path = tmp_path / "billing.csv"
    raw.to_csv(path, index=False)
    df, report = load_billing(path)
    assert report.is_valid
    assert len(df) == 2920
    assert pd.api.types.is_datetime64_any_dtype(df["date"])
    assert df["is_injected_anomaly"].sum() == 10


def test_load_billing_from_file_like(raw):
    buffer = io.StringIO(raw.to_csv(index=False))
    df, report = load_billing(buffer)
    assert len(df) == 2920 and report.stats["n_days"] == 730


def test_load_billing_rejects_invalid_file(tmp_path, raw):
    path = tmp_path / "bad.csv"
    raw.drop(columns=["service"]).to_csv(path, index=False)
    with pytest.raises(BillingValidationError) as excinfo:
        load_billing(path)
    assert "service" in str(excinfo.value)
    assert excinfo.value.report.is_valid is False


def test_load_billing_rejects_unreadable_file():
    with pytest.raises(BillingValidationError) as excinfo:
        load_billing(io.StringIO(""))
    assert "Could not read" in str(excinfo.value)


# ------------------------------------------------------------ aggregation ----
def test_daily_total(billing, daily):
    assert list(daily.columns) == ["date", "cost_usd"]
    assert len(daily) == 730
    assert daily["cost_usd"].sum() == pytest.approx(billing["cost_usd"].sum())
    first_day = billing[billing["date"] == daily.loc[0, "date"]]["cost_usd"].sum()
    assert daily.loc[0, "cost_usd"] == pytest.approx(first_day)


def test_daily_by_service(billing, daily):
    wide = daily_by_service(billing)
    assert wide.shape == (730, 4)
    assert set(wide.columns) == {"Compute", "Storage", "Database", "Networking"}
    np.testing.assert_allclose(wide.sum(axis=1).to_numpy(), daily["cost_usd"].to_numpy())


def test_daily_anomaly_flags(billing):
    flags = daily_anomaly_flags(billing)
    assert len(flags) == 730
    assert int(flags.sum()) == 10  # spikes are on 10 different days


def test_daily_anomaly_flags_requires_column(billing):
    with pytest.raises(KeyError):
        daily_anomaly_flags(billing.drop(columns=["is_injected_anomaly"]))


# --------------------------------------------------------------- features ----
def test_feature_table_shape(features):
    assert len(features) == 723
    assert list(features.columns) == ["date", "cost_usd"] + FEATURE_COLUMNS
    assert features["date"].iloc[0] == pd.Timestamp("2024-01-08")
    assert features["date"].iloc[-1] == pd.Timestamp("2025-12-30")
    assert not features.isna().any().any()
    assert features["day_index"].iloc[0] == 7


def test_calendar_features(features):
    assert set(features["day_of_week"]) == set(range(7))
    assert set(features["month"]) == set(range(1, 13))


def test_lag_and_rolling_values_are_correct(daily, features):
    cost = daily.set_index("date")["cost_usd"]
    for date in features["date"].iloc[[0, 1, 50, 400, -1]]:
        row = features[features["date"] == date].iloc[0]
        pos = cost.index.get_loc(date)
        assert row["lag_1"] == pytest.approx(cost.iloc[pos - 1])
        assert row["lag_7"] == pytest.approx(cost.iloc[pos - 7])
        assert row["rolling_7"] == pytest.approx(cost.iloc[pos - 7:pos].mean())
        assert row["cost_usd"] == pytest.approx(cost.iloc[pos])


def test_no_leakage_features_ignore_the_future(daily, features):
    """Changing the cost on day k must not change any feature of days <= k."""
    k = 400
    changed = daily.copy()
    changed.loc[k, "cost_usd"] *= 10
    new = make_features(changed)
    cutoff = daily.loc[k, "date"]
    before_old = features[features["date"] <= cutoff][FEATURE_COLUMNS].reset_index(drop=True)
    before_new = new[new["date"] <= cutoff][FEATURE_COLUMNS].reset_index(drop=True)
    pd.testing.assert_frame_equal(before_old, before_new)
    # ...and it does change the features of the following days (sanity check)
    after_old = features[features["date"] > cutoff]["lag_1"].iloc[0]
    after_new = new[new["date"] > cutoff]["lag_1"].iloc[0]
    assert after_old != after_new


def test_make_features_rejects_gaps(daily):
    gapped = daily.drop(index=100).reset_index(drop=True)
    with pytest.raises(ValueError, match="consecutive"):
        make_features(gapped)


def test_make_features_rejects_short_series(daily):
    with pytest.raises(ValueError, match="At least"):
        make_features(daily.head(5))


def test_make_features_rejects_string_dates(daily):
    bad = daily.copy()
    bad["date"] = bad["date"].dt.strftime("%Y-%m-%d")
    with pytest.raises(ValueError, match="datetime"):
        make_features(bad)


# ------------------------------------------------------------------ split ----
def test_split_matches_plan_numbers(features):
    s = chronological_split(features)
    assert len(s.train) == 578 and len(s.test) == 145
    assert s.train["date"].iloc[0] == pd.Timestamp("2024-01-08")
    assert s.train["date"].iloc[-1] == pd.Timestamp("2025-08-07")
    assert s.test["date"].iloc[0] == pd.Timestamp("2025-08-08")
    assert s.test["date"].iloc[-1] == pd.Timestamp("2025-12-30")


def test_validation_slice_comes_from_end_of_training(features):
    s = chronological_split(features)
    assert len(s.fit) == 491 and len(s.validation) == 87
    assert len(s.fit) + len(s.validation) == len(s.train)
    assert s.fit["date"].iloc[-1] < s.validation["date"].iloc[0]
    assert s.validation["date"].iloc[-1] == s.train["date"].iloc[-1]


def test_split_is_chronological_with_no_overlap(features):
    s = chronological_split(features)
    assert s.train["date"].max() < s.test["date"].min()
    assert set(s.train["date"]).isdisjoint(set(s.test["date"]))
    assert len(s.train) + len(s.test) == len(features)
    combined = pd.concat([s.train, s.test]).reset_index(drop=True)
    pd.testing.assert_frame_equal(combined, features)


def test_split_without_validation(features):
    s = chronological_split(features, validation_fraction=0.0)
    assert len(s.validation) == 0
    pd.testing.assert_frame_equal(s.fit, s.train)


@pytest.mark.parametrize("kwargs", [
    {"test_fraction": 0.0}, {"test_fraction": 1.0}, {"validation_fraction": -0.1},
    {"validation_fraction": 1.0},
])
def test_split_rejects_bad_fractions(features, kwargs):
    with pytest.raises(ValueError):
        chronological_split(features, **kwargs)


def test_split_rejects_unsorted_input(features):
    with pytest.raises(ValueError, match="sorted"):
        chronological_split(features.iloc[::-1])