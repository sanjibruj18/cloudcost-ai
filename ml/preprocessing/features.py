"""Feature engineering for the daily cost series.

Every feature for day t uses information from days before t only (or the
calendar), so there is no leakage from the future.
"""
import numpy as np
import pandas as pd

FEATURE_COLUMNS = ["day_index", "day_of_week", "month", "lag_1", "lag_7", "rolling_7"]
MIN_ROWS = 8  # need 7 days of history for lag_7 plus at least one usable row


def _check_daily(daily: pd.DataFrame) -> None:
    if not {"date", "cost_usd"}.issubset(daily.columns):
        raise ValueError("daily must have 'date' and 'cost_usd' columns.")
    if not pd.api.types.is_datetime64_any_dtype(daily["date"]):
        raise ValueError("'date' must be a datetime column.")
    if len(daily) < MIN_ROWS:
        raise ValueError(f"At least {MIN_ROWS} daily rows are required.")
    if daily["cost_usd"].isna().any():
        raise ValueError("'cost_usd' contains missing values.")
    steps = daily["date"].diff().dropna()
    if not (steps == pd.Timedelta(days=1)).all():
        raise ValueError("Dates must be sorted and consecutive (one row per day).")


def make_features(daily: pd.DataFrame) -> pd.DataFrame:
    """Build the model table from [date, cost_usd].

    day_index counts days from the first day of the input series (0-based) and is
    kept after the first rows are dropped. Rows without a full 7-day history
    (the first 7 days) are removed. rolling_7 is the mean of the previous 7 days
    (the current day is excluded).
    """
    _check_daily(daily)
    df = daily[["date", "cost_usd"]].copy().reset_index(drop=True)
    df["day_index"] = np.arange(len(df))
    df["day_of_week"] = df["date"].dt.day_of_week
    df["month"] = df["date"].dt.month
    df["lag_1"] = df["cost_usd"].shift(1)
    df["lag_7"] = df["cost_usd"].shift(7)
    df["rolling_7"] = df["cost_usd"].shift(1).rolling(7).mean()
    df = df.dropna(subset=["lag_1", "lag_7", "rolling_7"]).reset_index(drop=True)
    return df[["date", "cost_usd"] + FEATURE_COLUMNS]