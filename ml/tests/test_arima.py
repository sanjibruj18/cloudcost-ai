"""Tests for the ARIMA/SARIMA forecaster and the model comparison."""
import numpy as np
import pandas as pd
import pytest
from statsmodels.tsa.statespace.sarimax import SARIMAX

from data_generator.generate_billing import generate_billing
from ml.forecasting.arima import SarimaForecaster, candidate_arima_models
from ml.forecasting.comparison import write_comparison_markdown
from ml.forecasting.evaluate import evaluate_models
from ml.forecasting.models import LinearRegressionForecaster, SeasonalNaive
from ml.forecasting.reporting import metrics_excluding_dates
from ml.preprocessing.aggregation import daily_anomaly_flags, daily_total
from ml.preprocessing.features import make_features
from ml.preprocessing.split import chronological_split
from ml.preprocessing.validation import clean_billing

ORDER, SEASONAL = (0, 1, 1), (0, 1, 1, 7)


@pytest.fixture(scope="module")
def billing():
    return clean_billing(generate_billing())


@pytest.fixture(scope="module")
def split(billing):
    return chronological_split(make_features(daily_total(billing)))


@pytest.fixture(scope="module")
def fitted(split):
    return SarimaForecaster(ORDER, SEASONAL, "sarima_test").fit(split.train)


@pytest.fixture(scope="module")
def test_x(split):
    return split.test.drop(columns=["cost_usd"])


# ------------------------------------------------------------ basic behaviour ----
def test_predict_requires_fit(test_x):
    with pytest.raises(RuntimeError):
        SarimaForecaster(ORDER, SEASONAL).predict(test_x)
    with pytest.raises(RuntimeError):
        SarimaForecaster(ORDER, SEASONAL).summary_row()


def test_fit_requires_the_target_column(split):
    with pytest.raises(ValueError, match="target"):
        SarimaForecaster(ORDER, SEASONAL).fit(split.train.drop(columns=["cost_usd"]))


def test_predictions_cover_every_test_day(fitted, test_x):
    predictions = fitted.predict(test_x)
    assert predictions.shape == (145,)
    assert np.isfinite(predictions).all()
    assert predictions.min() > 80 and predictions.max() < 250       # plausible USD per day


def test_summary_row_and_fit_information(fitted):
    row = fitted.summary_row()
    assert row["model"] == "sarima_test"
    assert row["order"] == "(0, 1, 1)" and row["seasonal_order"] == "(0, 1, 1, 7)"
    assert np.isfinite(row["aic"]) and row["converged"] is True
    assert isinstance(fitted.fit_warnings, list)


# ------------------------------------------------------- correctness / no leakage ----
def test_first_prediction_equals_a_plain_one_step_forecast(split, fitted, test_x):
    results = SARIMAX(split.train["cost_usd"].to_numpy(float), order=ORDER, seasonal_order=SEASONAL).fit(disp=False)
    assert fitted.predict(test_x)[0] == pytest.approx(float(results.forecast(1)[0]), rel=1e-6)


def test_a_single_row_gives_the_same_first_prediction(fitted, test_x):
    full = fitted.predict(test_x)
    assert fitted.predict(test_x.iloc[:1])[0] == pytest.approx(full[0])


def test_prediction_for_day_i_depends_only_on_costs_before_day_i(fitted, test_x):
    base = fitted.predict(test_x)
    k = 40
    tampered = test_x.copy()
    tampered.loc[tampered.index[k], "lag_1"] *= 2          # a different actual cost for day k-1
    changed = fitted.predict(tampered)
    np.testing.assert_allclose(changed[:k], base[:k])      # earlier days are not affected
    assert not np.allclose(changed[k:], base[k:])          # later days react to the new actual


def test_predictions_ignore_a_target_column(fitted, test_x):
    with_target = test_x.copy()
    with_target["cost_usd"] = 1e9
    np.testing.assert_allclose(fitted.predict(with_target), fitted.predict(test_x))


def test_predict_rejects_rows_that_do_not_follow_the_training_period(split, fitted):
    inside_training = split.train.tail(30).drop(columns=["cost_usd"])
    with pytest.raises(ValueError, match="directly follow"):
        fitted.predict(inside_training)
    with pytest.raises(ValueError, match="directly follow"):
        fitted.predict(split.test.drop(columns=["cost_usd"]).iloc[::-1])
    gapped = split.test.drop(columns=["cost_usd"]).drop(index=split.test.index[10])
    with pytest.raises(ValueError, match="directly follow"):
        fitted.predict(gapped)


def test_fit_warnings_are_captured_not_leaked(split):
    import warnings

    model = SarimaForecaster((2, 1, 2), (0, 0, 0, 0), "arima_212")
    with warnings.catch_warnings():
        warnings.simplefilter("error")          # any leaked warning would raise here
        model.fit(split.train)
    assert any("Non-invertible" in w for w in model.fit_warnings)


# ---------------------------------------------------------------- candidates ----
def test_candidate_models():
    models = candidate_arima_models()
    assert list(models) == ["arima_212", "sarima_011_011_7", "sarima_111_011_7",
                            "sarima_111_111_7", "sarima_212_111_7"]
    assert models["arima_212"].order == (2, 1, 2) and models["arima_212"].seasonal_order == (0, 0, 0, 0)
    for name, model in models.items():
        assert model.name == name


# ---------------------------------------------------------- fair evaluation ----
@pytest.fixture(scope="module")
def result(billing):
    features = make_features(daily_total(billing))
    models = {
        "seasonal_naive": SeasonalNaive(),
        "linear_regression": LinearRegressionForecaster("onehot", "linear_regression"),
        **candidate_arima_models(),
    }
    return evaluate_models(features, models)


def test_all_models_are_scored_on_the_same_test_set(result):
    for model_result in result.models.values():
        predictions = model_result.test_predictions
        assert len(predictions) == 145
        assert predictions["date"].iloc[0] == pd.Timestamp("2025-08-08")
        assert predictions["date"].iloc[-1] == pd.Timestamp("2025-12-30")
        np.testing.assert_allclose(predictions["actual"], result.split.test["cost_usd"])


def test_arima_models_are_scored_like_the_others(result):
    table = result.metrics_table("test").set_index("model")
    assert len(table) == 7
    assert (table["mae"] > 0).all() and table.notna().all().all()


def test_weekly_seasonality_is_what_arima_needs(result):
    validation = result.metrics_table("validation").set_index("model")["mae"]
    # the report's non-seasonal ARIMA(2,1,2) cannot represent the weekday pattern
    assert validation["sarima_011_011_7"] < 0.7 * validation["arima_212"]


def test_the_choice_between_arima_models_uses_validation_only(result):
    names = ["arima_212", "sarima_011_011_7", "sarima_111_011_7", "sarima_111_111_7", "sarima_212_111_7"]
    chosen = result.best_on_validation(names)
    validation = {n: result.models[n].validation_metrics["mae"] for n in names}
    assert chosen == min(validation, key=validation.get)


# ------------------------------------------------------------------- report ----
def test_comparison_markdown_is_written(result, billing, tmp_path):
    flags = daily_anomaly_flags(billing)
    excluding = metrics_excluding_dates(result, flags[flags].index)
    models = candidate_arima_models()
    fit_info = pd.DataFrame([{"model": "arima_212", "order": "(2, 1, 2)", "aic": 1.0}])
    path = write_comparison_markdown(
        result, tmp_path / "cmp.md", "seasonal_naive",
        {"ARIMA family": result.best_on_validation(list(models))}, fit_info, excluding, title="Test title",
    )
    text = path.read_text(encoding="utf-8")
    assert text.startswith("# Test title")
    assert "ARIMA family" in text and "best model overall on validation" in text
    assert "Test metrics" in text and "without the injected-spike days" in text