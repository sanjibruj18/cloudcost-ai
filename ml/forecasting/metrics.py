"""Forecast error metrics: MAE, RMSE, MAPE and WAPE."""
from typing import Optional

import numpy as np


def _prepare(y_true, y_pred):
    actual = np.asarray(y_true, dtype=float)
    predicted = np.asarray(y_pred, dtype=float)
    if actual.shape != predicted.shape or actual.ndim != 1:
        raise ValueError("y_true and y_pred must be one-dimensional and the same length.")
    if len(actual) == 0:
        raise ValueError("At least one observation is required.")
    if not (np.isfinite(actual).all() and np.isfinite(predicted).all()):
        raise ValueError("y_true and y_pred must not contain NaN or infinite values.")
    return actual, predicted


def mae(y_true, y_pred) -> float:
    """Mean absolute error, in the unit of the data (USD per day)."""
    actual, predicted = _prepare(y_true, y_pred)
    return float(np.mean(np.abs(actual - predicted)))


def rmse(y_true, y_pred) -> float:
    """Root mean squared error; punishes large misses more than MAE."""
    actual, predicted = _prepare(y_true, y_pred)
    return float(np.sqrt(np.mean((actual - predicted) ** 2)))


def mape(y_true, y_pred) -> Optional[float]:
    """Mean absolute percentage error in percent.

    Returns None when any actual value is zero, because the percentage is then undefined.
    Use wape() instead in that case.
    """
    actual, predicted = _prepare(y_true, y_pred)
    if np.any(actual == 0):
        return None
    return float(np.mean(np.abs((actual - predicted) / actual)) * 100)


def wape(y_true, y_pred) -> Optional[float]:
    """Weighted absolute percentage error in percent: sum(|error|) / sum(|actual|).

    Returns None if the actual values add up to zero.
    """
    actual, predicted = _prepare(y_true, y_pred)
    denominator = float(np.sum(np.abs(actual)))
    if denominator == 0:
        return None
    return float(np.sum(np.abs(actual - predicted)) / denominator * 100)


def compute_metrics(y_true, y_pred) -> dict:
    """All four metrics as a dict. mape is None if an actual value is zero."""
    return {
        "mae": mae(y_true, y_pred),
        "rmse": rmse(y_true, y_pred),
        "mape": mape(y_true, y_pred),
        "wape": wape(y_true, y_pred),
    }