"""Tests for the LSTM forecaster."""
import numpy as np
import pandas as pd
import pytest

from data_generator.generate_billing import generate_billing
from ml.forecasting.evaluate import evaluate_models
from ml.forecasting.lstm import LstmForecaster, candidate_lstm_models
from ml.forecasting.models import SeasonalNaive
from ml.preprocessing.aggregation import daily_total
from ml.preprocessing.features import make_features
from ml.preprocessing.split import chronological_split
from ml.preprocessing.validation import clean_billing

QUICK = dict(units=8, max_epochs=5, name="lstm_test")     # few epochs: the tests check behaviour, not accuracy


@pytest.fixture(scope="module")
def billing():
    return clean_billing(generate_billing())


@pytest.fixture(scope="module")
def split(billing):
    return chronological_split(make_features(daily_total(billing)))


@pytest.fixture(scope="module")
def fitted(split):
    return LstmForecaster(**QUICK).fit(split.train)


@pytest.fixture(scope="module")
def test_x(split):
    return split.test.drop(columns=["cost_usd"])


# ------------------------------------------------------------ basic behaviour ----
def test_predict_requires_fit(test_x):
    with pytest.raises(RuntimeError):
        LstmForecaster(**QUICK).predict(test_x)
    with pytest.raises(RuntimeError):
        LstmForecaster(**QUICK).summary_row()


def test_fit_requires_the_target_column(split):
    with pytest.raises(ValueError, match="target"):
        LstmForecaster(**QUICK).fit(split.train.drop(columns=["cost_usd"]))


def test_fit_rejects_a_table_that_is_too_short(split):
    with pytest.raises(ValueError, match="rows are required"):
        LstmForecaster(**QUICK).fit(split.train.head(30))


def test_invalid_settings_are_rejected():
    with pytest.raises(ValueError):
        LstmForecaster(window=1)
    with pytest.raises(ValueError):
        LstmForecaster(units=0)
    with pytest.raises(ValueError):
        LstmForecaster(validation_fraction=0)
    with pytest.raises(ValueError):
        LstmForecaster(validation_fraction=0.6)
    with pytest.raises(ValueError):
        LstmForecaster(max_epochs=0)


def test_predictions_cover_every_test_day(fitted, test_x):
    predictions = fitted.predict(test_x)
    assert predictions.shape == (145,)
    assert np.isfinite(predictions).all()
    assert predictions.min() > 0 and predictions.max() < 500


def test_summary_row_and_training_information(fitted):
    row = fitted.summary_row()
    assert row["model"] == "lstm_test" and row["window"] == 14 and row["units"] == 8
    assert 1 <= row["epochs_run"] <= 5
    assert 1 <= row["best_epoch"] <= row["epochs_run"]
    assert np.isfinite(row["holdout_mae_usd"]) and row["holdout_mae_usd"] > 0


# ------------------------------------------------------- correctness / no leakage ----
def test_scaling_uses_the_training_data_only(split, fitted):
    costs = split.train["cost_usd"].to_numpy(float)
    assert fitted.mean_ == pytest.approx(costs.mean())
    assert fitted.std_ == pytest.approx(costs.std())


def test_early_stopping_holds_back_the_last_part_of_training(split, fitted):
    total = len(split.train) - 14
    assert fitted.n_fit_samples + fitted.n_holdout_samples == total
    assert fitted.n_holdout_samples == round(0.15 * total) > 0


def test_prediction_for_day_i_depends_only_on_the_14_days_before_it(fitted, test_x):
    base = fitted.predict(test_x)
    k = 40
    tampered = test_x.copy()
    tampered.loc[tampered.index[k], "lag_1"] *= 2           # a different actual cost for day k-1
    changed = fitted.predict(tampered)
    np.testing.assert_allclose(changed[:k], base[:k], rtol=1e-5)          # earlier days: not affected
    assert abs(changed[k] - base[k]) > 1e-6                               # day k reacts to the new actual
    np.testing.assert_allclose(changed[k + 14:], base[k + 14:], rtol=1e-5)  # 14 days later it is forgotten


def test_predictions_ignore_a_target_column(fitted, test_x):
    with_target = test_x.copy()
    with_target["cost_usd"] = 1e9
    np.testing.assert_allclose(fitted.predict(with_target), fitted.predict(test_x), rtol=1e-5)


def test_predict_rejects_rows_that_do_not_follow_the_training_period(split, fitted):
    inside_training = split.train.tail(30).drop(columns=["cost_usd"])
    with pytest.raises(ValueError, match="directly follow"):
        fitted.predict(inside_training)
    with pytest.raises(ValueError, match="directly follow"):
        fitted.predict(split.test.drop(columns=["cost_usd"]).iloc[::-1])
    gapped = split.test.drop(columns=["cost_usd"]).drop(index=split.test.index[10])
    with pytest.raises(ValueError, match="directly follow"):
        fitted.predict(gapped)


def test_a_single_row_gives_the_same_first_prediction(fitted, test_x):
    full = fitted.predict(test_x)
    assert fitted.predict(test_x.iloc[:1])[0] == pytest.approx(full[0], abs=1e-3)


def test_the_same_seed_gives_the_same_predictions(split, test_x):
    first = LstmForecaster(units=8, max_epochs=3, seed=7).fit(split.train).predict(test_x)
    second = LstmForecaster(units=8, max_epochs=3, seed=7).fit(split.train).predict(test_x)
    np.testing.assert_allclose(first, second, rtol=1e-5)


# ---------------------------------------------------------------- candidates ----
def test_candidate_models():
    models = candidate_lstm_models()
    assert list(models) == ["lstm_16", "lstm_32"]
    assert models["lstm_16"].units == 16 and models["lstm_32"].units == 32
    for name, model in models.items():
        assert model.name == name and model.window == 14


# ---------------------------------------------------------- fair evaluation ----
def test_the_lstm_is_scored_on_the_same_test_set_as_the_others(billing):
    features = make_features(daily_total(billing))
    result = evaluate_models(features, {"seasonal_naive": SeasonalNaive(), "lstm_test": LstmForecaster(**QUICK)})
    predictions = result.models["lstm_test"].test_predictions
    assert len(predictions) == 145
    assert predictions["date"].iloc[0] == pd.Timestamp("2025-08-08")
    assert predictions["date"].iloc[-1] == pd.Timestamp("2025-12-30")
    np.testing.assert_allclose(predictions["actual"], result.split.test["cost_usd"])
    assert set(result.metrics_table("test")["model"]) == {"seasonal_naive", "lstm_test"}