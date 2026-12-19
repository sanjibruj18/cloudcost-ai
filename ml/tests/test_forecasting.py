"""Tests for ml.forecasting: metrics, models, fair evaluation and reporting."""
import numpy as np
import pandas as pd
import pytest

from data_generator.generate_billing import generate_billing
from ml.forecasting.evaluate import evaluate_models
from ml.forecasting.metrics import compute_metrics, mae, mape, rmse, wape
from ml.forecasting.models import (
    SeasonalNaive,
    LinearRegressionForecaster,
    candidate_models,
)
from ml.forecasting.reporting import (
    metrics_excluding_dates,
    plot_mae_comparison,
    plot_test_predictions,
    write_results_markdown,
)
from ml.preprocessing.aggregation import daily_anomaly_flags, daily_total
from ml.preprocessing.features import FEATURE_COLUMNS, make_features
from ml.preprocessing.split import chronological_split
from ml.preprocessing.validation import clean_billing


@pytest.fixture(scope="module")
def billing():
    return clean_billing(generate_billing())


@pytest.fixture(scope="module")
def features(billing):
    return make_features(daily_total(billing))


@pytest.fixture(scope="module")
def split(features):
    return chronological_split(features)


@pytest.fixture(scope="module")
def result(features):
    return evaluate_models(features, candidate_models())


# ---------------------------------------------------------------- metrics ----
def test_metrics_known_values():
    actual, predicted = [100, 200], [110, 190]
    assert mae(actual, predicted) == pytest.approx(10.0)
    assert rmse(actual, predicted) == pytest.approx(10.0)
    assert mape(actual, predicted) == pytest.approx(7.5)            # (10% + 5%) / 2
    assert wape(actual, predicted) == pytest.approx(20 / 300 * 100)


def test_rmse_is_never_smaller_than_mae_and_punishes_large_misses():
    actual = np.array([100.0, 100.0, 100.0, 100.0])
    even = actual + 10                                   # four errors of 10
    spiky = actual + np.array([0, 0, 0, 40])             # one error of 40
    assert mae(actual, even) == mae(actual, spiky) == 10.0
    assert rmse(actual, spiky) > rmse(actual, even)
    assert rmse(actual, even) >= mae(actual, even)


def test_perfect_forecast_has_zero_error():
    values = [10.0, 20.0, 30.0]
    assert compute_metrics(values, values) == {"mae": 0.0, "rmse": 0.0, "mape": 0.0, "wape": 0.0}


def test_zero_actuals_make_mape_undefined_but_wape_works():
    metrics = compute_metrics([0.0, 100.0], [10.0, 90.0])
    assert metrics["mape"] is None
    assert metrics["wape"] == pytest.approx(20 / 100 * 100)
    assert wape([0.0, 0.0], [1.0, 1.0]) is None


@pytest.mark.parametrize("actual, predicted", [
    ([1, 2, 3], [1, 2]),            # different lengths
    ([], []),                       # empty
    ([1.0, np.nan], [1.0, 2.0]),    # NaN
    ([1.0, 2.0], [1.0, np.inf]),    # infinite
])
def test_metrics_reject_invalid_input(actual, predicted):
    with pytest.raises(ValueError):
        compute_metrics(actual, predicted)


# ----------------------------------------------------------------- models ----
def test_seasonal_naive_predicts_the_value_from_seven_days_ago(features):
    model = SeasonalNaive().fit(features)
    predictions = model.predict(features.drop(columns=["cost_usd"]))
    np.testing.assert_allclose(predictions, features["lag_7"].to_numpy())


def test_linear_regression_requires_fit_before_predict(features):
    model = LinearRegressionForecaster()
    with pytest.raises(RuntimeError):
        model.predict(features.drop(columns=["cost_usd"]))
    with pytest.raises(RuntimeError):
        model.coefficients()


def test_linear_regression_design_matrices(features):
    numeric = LinearRegressionForecaster("numeric").design_matrix(features)
    assert list(numeric.columns) == FEATURE_COLUMNS
    onehot = LinearRegressionForecaster("onehot").design_matrix(features)
    assert onehot.shape == (len(features), 4 + 6 + 11)             # 4 numeric + 6 weekday + 11 month
    assert set(onehot["dow_5"]) <= {0.0, 1.0}
    # each row has at most one weekday flag and at most one month flag
    assert (onehot[[f"dow_{d}" for d in range(1, 7)]].sum(axis=1) <= 1).all()
    assert (onehot[[f"month_{m}" for m in range(2, 13)]].sum(axis=1) <= 1).all()


def test_linear_regression_rejects_bad_settings_and_missing_columns(features):
    with pytest.raises(ValueError):
        LinearRegressionForecaster("ordinal")
    model = LinearRegressionForecaster()
    with pytest.raises(ValueError, match="target"):
        model.fit(features.drop(columns=["cost_usd"]))
    with pytest.raises(ValueError, match="Missing feature"):
        model.design_matrix(features.drop(columns=["lag_1"]))


def test_linear_regression_recovers_an_exact_linear_relationship():
    rng = np.random.default_rng(1)
    n = 200
    table = pd.DataFrame({
        "date": pd.date_range("2024-01-08", periods=n),
        "day_index": np.arange(7, 7 + n), "day_of_week": 0, "month": 1,
        "lag_1": rng.uniform(80, 160, n), "lag_7": rng.uniform(80, 160, n),
        "rolling_7": rng.uniform(80, 160, n),
    })
    table["cost_usd"] = 5 + 0.5 * table["lag_1"] + 0.2 * table["rolling_7"]
    model = LinearRegressionForecaster("numeric").fit(table)
    np.testing.assert_allclose(model.predict(table.drop(columns=["cost_usd"])),
                               table["cost_usd"], atol=1e-6)
    coefficients = model.coefficients()
    assert coefficients["lag_1"] == pytest.approx(0.5, abs=1e-6)
    assert coefficients["rolling_7"] == pytest.approx(0.2, abs=1e-6)


def test_predictions_do_not_depend_on_the_target_column(split):
    model = LinearRegressionForecaster().fit(split.train)
    without_target = split.test.drop(columns=["cost_usd"])
    with_target = split.test.copy()
    with_target["cost_usd"] = 1e9                       # absurd values must change nothing
    np.testing.assert_allclose(model.predict(without_target), model.predict(with_target))


def test_candidate_models_have_unique_names():
    models = candidate_models()
    assert list(models) == ["seasonal_naive", "linear_regression_numeric", "linear_regression_onehot"]
    for key, model in models.items():
        assert model.name == key


# ------------------------------------------------------------- evaluation ----
def test_evaluation_uses_the_planned_split(result):
    assert len(result.split.train) == 578 and len(result.split.test) == 145
    assert len(result.split.fit) == 491 and len(result.split.validation) == 87
    for model_result in result.models.values():
        predictions = model_result.test_predictions
        assert list(predictions.columns) == ["date", "actual", "predicted"]
        assert len(predictions) == 145
        assert predictions["date"].iloc[0] == pd.Timestamp("2025-08-08")
        assert predictions["date"].iloc[-1] == pd.Timestamp("2025-12-30")
        np.testing.assert_allclose(predictions["actual"], result.split.test["cost_usd"])
        assert predictions["predicted"].notna().all()


def test_metrics_tables_have_every_model_and_metric(result):
    for which in ("validation", "test"):
        table = result.metrics_table(which)
        assert list(table["model"]) == list(candidate_models())
        assert list(table.columns) == ["model", "mae", "rmse", "mape", "wape"]
        assert (table["mae"] > 0).all()
        assert (table["rmse"] >= table["mae"]).all()


def test_naive_result_matches_an_independent_calculation(result, split):
    expected = float(np.mean(np.abs(split.test["cost_usd"] - split.test["lag_7"])))
    assert result.models["seasonal_naive"].test_metrics["mae"] == pytest.approx(expected)


def test_improvement_vs_baseline(result):
    improvement = result.improvement_vs("seasonal_naive")
    assert improvement["seasonal_naive"] == pytest.approx(0.0)
    base = result.models["seasonal_naive"].test_metrics["mae"]
    onehot = result.models["linear_regression_onehot"].test_metrics["mae"]
    assert improvement["linear_regression_onehot"] == pytest.approx((base - onehot) / base * 100)


def test_model_choice_uses_only_the_validation_scores(result):
    chosen = result.best_on_validation(["linear_regression_numeric", "linear_regression_onehot"])
    validation = {n: result.models[n].validation_metrics["mae"]
                  for n in ("linear_regression_numeric", "linear_regression_onehot")}
    assert chosen == min(validation, key=validation.get)


class SpyModel:
    """Records what the evaluation shows it."""
    name = "spy"

    def __init__(self):
        self.fit_sizes, self.predict_columns, self.fit_last_dates = [], [], []

    def fit(self, train):
        self.fit_sizes.append(len(train))
        self.fit_last_dates.append(train["date"].max())
        return self

    def predict(self, features):
        self.predict_columns.append(list(features.columns))
        self.last_predicted_first_date = features["date"].min()
        return features["lag_7"].to_numpy(dtype=float)


def test_evaluation_protocol_no_target_no_future_data(features):
    spy = SpyModel()
    result = evaluate_models(features, {"spy": spy})
    # fitted twice: on `fit` (491 rows) for validation, then on `train` (578 rows) for the final test
    assert spy.fit_sizes == [491, 578]
    # the model never receives the target column when predicting
    assert all("cost_usd" not in columns for columns in spy.predict_columns)
    # the data it learns from ends before the period it predicts
    assert spy.fit_last_dates[0] == result.split.fit["date"].max() < result.split.validation["date"].min()
    assert spy.fit_last_dates[1] == result.split.train["date"].max() < result.split.test["date"].min()


def test_leakage_changing_test_costs_does_not_change_the_fitted_model(split):
    base = LinearRegressionForecaster().fit(split.train)
    tampered_test = split.test.copy()
    tampered_test["cost_usd"] *= 5
    again = LinearRegressionForecaster().fit(split.train)          # test rows never enter fit()
    pd.testing.assert_series_equal(base.coefficients(), again.coefficients())
    assert tampered_test["cost_usd"].iloc[0] != split.test["cost_usd"].iloc[0]


def test_evaluation_accepts_a_custom_split(features):
    custom = chronological_split(features, test_fraction=0.1, validation_fraction=0.2)
    result = evaluate_models(features, {"seasonal_naive": SeasonalNaive()}, split=custom)
    assert len(result.models["seasonal_naive"].test_predictions) == len(custom.test)


# -------------------------------------------------------------- reporting ----
def test_metrics_excluding_dates(result, billing):
    flags = daily_anomaly_flags(billing)
    spike_dates = flags[flags].index
    table = metrics_excluding_dates(result, spike_dates)
    in_test = [d for d in spike_dates if d >= pd.Timestamp("2025-08-08")]
    assert (table["days"] == 145 - len(in_test)).all()
    assert len(in_test) == 3
    # removing the unpredictable spike days lowers the errors
    full = result.metrics_table("test").set_index("model")["rmse"]
    kept = table.set_index("model")["rmse"]
    assert (kept < full[kept.index]).all()


def test_reports_are_written(result, billing, tmp_path):
    flags = daily_anomaly_flags(billing)
    spike_dates = flags[flags].index
    excluding = metrics_excluding_dates(result, spike_dates)
    figure1 = plot_test_predictions(result, tmp_path / "pred.png",
                                    ["seasonal_naive", "linear_regression_onehot"], spike_dates)
    figure2 = plot_mae_comparison(result, tmp_path / "mae.png")
    summary = write_results_markdown(result, tmp_path / "res.md", "linear_regression_onehot",
                                     "seasonal_naive", excluding)
    assert figure1.stat().st_size > 5_000 and figure2.stat().st_size > 5_000
    text = summary.read_text(encoding="utf-8")
    assert "Test metrics" in text and "linear_regression_onehot" in text
    assert "without the injected-spike days" in text