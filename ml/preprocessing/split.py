"""Chronological train / validation / test split (never shuffled)."""
from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class SplitResult:
    """train = fit + validation (earliest rows); test = the latest rows.

    Tune on fit -> validation. Refit the chosen model on train. Score on test once.
    """
    train: pd.DataFrame
    fit: pd.DataFrame
    validation: pd.DataFrame
    test: pd.DataFrame


def chronological_split(
    features: pd.DataFrame,
    test_fraction: float = 0.2,
    validation_fraction: float = 0.15,
) -> SplitResult:
    """Split by time. validation_fraction is taken from the END of the training part."""
    if not 0 < test_fraction < 1:
        raise ValueError("test_fraction must be between 0 and 1.")
    if not 0 <= validation_fraction < 1:
        raise ValueError("validation_fraction must be from 0 up to (not including) 1.")
    if not features["date"].is_monotonic_increasing:
        raise ValueError("features must be sorted by date.")

    n = len(features)
    n_test = int(round(n * test_fraction))
    n_train = n - n_test
    n_validation = int(round(n_train * validation_fraction))
    n_fit = n_train - n_validation
    if n_test < 1 or n_fit < 1:
        raise ValueError("Not enough rows for the requested split.")

    train = features.iloc[:n_train].reset_index(drop=True)
    fit = features.iloc[:n_fit].reset_index(drop=True)
    validation = features.iloc[n_fit:n_train].reset_index(drop=True)
    test = features.iloc[n_train:].reset_index(drop=True)
    return SplitResult(train=train, fit=fit, validation=validation, test=test)