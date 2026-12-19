"""Forecasting models that share one interface.

Every model implements:
    fit(train)    train: feature table WITH the target column `cost_usd`
    predict(X)    X: feature table WITHOUT the target; returns one prediction per row

The task is one-step-ahead: the prediction for day t may use the actual costs of
days before t (through the lag and rolling features), but never the cost of day t.
"""
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression

from ml.preprocessing.features import FEATURE_COLUMNS

TARGET = "cost_usd"
NUMERIC_FEATURES = ["day_index", "lag_1", "lag_7", "rolling_7"]


class SeasonalNaive:
    """Predicts today's cost as the cost seven days ago (the baseline to beat)."""

    name = "seasonal_naive"

    def fit(self, train: pd.DataFrame) -> "SeasonalNaive":
        return self  # nothing to learn

    def predict(self, features: pd.DataFrame) -> np.ndarray:
        return features["lag_7"].to_numpy(dtype=float)


class LinearRegressionForecaster:
    """Linear Regression on the six features from the plan.

    calendar_encoding:
      "numeric"  day_of_week (0-6) and month (1-12) are used as plain numbers, as in the report
      "onehot"   day_of_week and month become 0/1 indicator columns (Monday and January are
                 the reference categories)
    """

    def __init__(self, calendar_encoding: str = "onehot", name: str = "linear_regression"):
        if calendar_encoding not in ("numeric", "onehot"):
            raise ValueError("calendar_encoding must be 'numeric' or 'onehot'.")
        self.calendar_encoding = calendar_encoding
        self.name = name
        self._model = LinearRegression()
        self._columns: list[str] = []
        self._fitted = False

    def design_matrix(self, features: pd.DataFrame) -> pd.DataFrame:
        """Turn the feature table into the numeric matrix the regression uses."""
        missing = [c for c in FEATURE_COLUMNS if c not in features.columns]
        if missing:
            raise ValueError(f"Missing feature column(s): {', '.join(missing)}")
        if self.calendar_encoding == "numeric":
            return features[FEATURE_COLUMNS].astype(float).reset_index(drop=True)

        matrix = features[NUMERIC_FEATURES].astype(float).reset_index(drop=True)
        weekday = features["day_of_week"].to_numpy()
        month = features["month"].to_numpy()
        for day in range(1, 7):
            matrix[f"dow_{day}"] = (weekday == day).astype(float)
        for m in range(2, 13):
            matrix[f"month_{m}"] = (month == m).astype(float)
        return matrix

    def fit(self, train: pd.DataFrame) -> "LinearRegressionForecaster":
        if TARGET not in train.columns:
            raise ValueError(f"The training table needs the target column '{TARGET}'.")
        X = self.design_matrix(train)
        self._columns = list(X.columns)
        self._model.fit(X, train[TARGET].to_numpy(dtype=float))
        self._fitted = True
        return self

    def predict(self, features: pd.DataFrame) -> np.ndarray:
        if not self._fitted:
            raise RuntimeError("Call fit() before predict().")
        X = self.design_matrix(features)[self._columns]
        return self._model.predict(X)

    def coefficients(self) -> pd.Series:
        """Fitted coefficients by column name (the intercept is under 'intercept')."""
        if not self._fitted:
            raise RuntimeError("Call fit() before coefficients().")
        values = pd.Series(self._model.coef_, index=self._columns)
        return pd.concat([pd.Series({"intercept": float(self._model.intercept_)}), values])


def candidate_models() -> dict:
    """The models compared in Step 6. Both Linear Regression variants use the same six features."""
    return {
        "seasonal_naive": SeasonalNaive(),
        "linear_regression_numeric": LinearRegressionForecaster("numeric", "linear_regression_numeric"),
        "linear_regression_onehot": LinearRegressionForecaster("onehot", "linear_regression_onehot"),
    }