"""ARIMA / SARIMA forecaster with the same interface as the other models.

One-step-ahead evaluation: the parameters are learned from the training period only.
To predict day t, the model's state is updated with the ACTUAL costs of the days before t
(taken from the lag_1 column of the features it is given); the cost of day t itself is
never used. This is the same information the Linear Regression receives through lag_1,
lag_7 and rolling_7, so the comparison is fair.
"""
import warnings

import numpy as np
import pandas as pd
from statsmodels.tsa.statespace.sarimax import SARIMAX

from ml.forecasting.models import TARGET


class SarimaForecaster:
    """SARIMAX(order, seasonal_order) without extra regressors.

    order           (p, d, q)
    seasonal_order  (P, D, Q, s); (0, 0, 0, 0) means plain ARIMA
    """

    def __init__(self, order=(2, 1, 2), seasonal_order=(0, 0, 0, 0), name=None, maxiter=200):
        self.order = tuple(order)
        self.seasonal_order = tuple(seasonal_order)
        self.name = name or "sarima"
        self.maxiter = maxiter
        self._results = None
        self._n_train = 0
        self._last_date = None
        self._last_value = None
        self.fit_warnings: list[str] = []
        self.aic = None
        self.converged = None

    def fit(self, train: pd.DataFrame) -> "SarimaForecaster":
        if TARGET not in train.columns:
            raise ValueError(f"The training table needs the target column '{TARGET}'.")
        values = train[TARGET].to_numpy(dtype=float)
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            model = SARIMAX(values, order=self.order, seasonal_order=self.seasonal_order)
            self._results = model.fit(disp=False, maxiter=self.maxiter)
        self.fit_warnings = sorted({str(w.message) for w in caught})
        self._n_train = len(values)
        self._last_date = pd.Timestamp(train["date"].iloc[-1])
        self._last_value = float(values[-1])
        self.aic = float(self._results.aic)
        retvals = getattr(self._results, "mle_retvals", None) or {}
        self.converged = bool(retvals.get("converged", True))
        return self

    def _check_follows_training(self, features: pd.DataFrame) -> None:
        dates = pd.to_datetime(features["date"]).reset_index(drop=True)
        message = "The rows to predict must be consecutive days that directly follow the training period."
        if dates.iloc[0] != self._last_date + pd.Timedelta(days=1):
            raise ValueError(message)
        if len(dates) > 1 and not (dates.diff().dropna() == pd.Timedelta(days=1)).all():
            raise ValueError(message)
        if not np.isclose(float(features["lag_1"].iloc[0]), self._last_value):
            raise ValueError(message)

    def predict(self, features: pd.DataFrame) -> np.ndarray:
        if self._results is None:
            raise RuntimeError("Call fit() before predict().")
        self._check_follows_training(features)
        n = len(features)
        # lag_1 of row i is the actual cost of the previous day, so rows 1..n-1 give the
        # actual costs of the days before rows 1..n-1. The last row's own cost is never needed.
        known = features["lag_1"].to_numpy(dtype=float)[1:]
        results = self._results.append(known, refit=False) if n > 1 else self._results
        predicted = results.get_prediction(start=self._n_train, end=self._n_train + n - 1).predicted_mean
        return np.asarray(predicted, dtype=float)

    def summary_row(self) -> dict:
        """Settings and fit information for reports."""
        if self._results is None:
            raise RuntimeError("Call fit() before summary_row().")
        return {
            "model": self.name,
            "order": str(self.order),
            "seasonal_order": str(self.seasonal_order),
            "aic": self.aic,
            "converged": self.converged,
            "fit_warnings": len(self.fit_warnings),
        }


def candidate_arima_models() -> dict:
    """ARIMA candidates. The first is the configuration from the original report."""
    return {
        "arima_212": SarimaForecaster((2, 1, 2), (0, 0, 0, 0), "arima_212"),
        "sarima_011_011_7": SarimaForecaster((0, 1, 1), (0, 1, 1, 7), "sarima_011_011_7"),
        "sarima_111_011_7": SarimaForecaster((1, 1, 1), (0, 1, 1, 7), "sarima_111_011_7"),
        "sarima_111_111_7": SarimaForecaster((1, 1, 1), (1, 1, 1, 7), "sarima_111_111_7"),
        "sarima_212_111_7": SarimaForecaster((2, 1, 2), (1, 1, 1, 7), "sarima_212_111_7"),
    }