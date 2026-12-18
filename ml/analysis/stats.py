"""Numbers behind the exploratory analysis: patterns, service summary, stationarity."""
import warnings

import numpy as np
import pandas as pd
from statsmodels.tsa.stattools import adfuller

from ml.preprocessing.aggregation import daily_by_service

WEEKDAY_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def weekday_profile(daily: pd.DataFrame) -> pd.DataFrame:
    """Mean daily cost for each weekday and its ratio to the overall mean."""
    day_of_week = daily["date"].dt.day_of_week
    by_day = daily.groupby(day_of_week)["cost_usd"].mean().reindex(range(7))
    overall = daily["cost_usd"].mean()
    return pd.DataFrame({
        "weekday": WEEKDAY_NAMES,
        "mean_cost_usd": by_day.to_numpy(),
        "ratio_to_overall": (by_day / overall).to_numpy(),
    })


def monthly_profile(daily: pd.DataFrame) -> pd.DataFrame:
    """Mean daily cost per calendar month (rows 1-12), one column per year."""
    frame = pd.DataFrame({
        "year": daily["date"].dt.year,
        "month": daily["date"].dt.month,
        "cost_usd": daily["cost_usd"],
    })
    table = frame.pivot_table(index="month", columns="year", values="cost_usd", aggfunc="mean")
    table.columns.name = None
    return table.reindex(range(1, 13))


def service_summary(billing: pd.DataFrame, window: int = 60) -> pd.DataFrame:
    """Total cost, share, mean daily cost and growth (last vs first `window` days)."""
    wide = daily_by_service(billing)
    total = wide.sum()
    first = wide.iloc[:window].mean()
    last = wide.iloc[-window:].mean()
    out = pd.DataFrame({
        "service": wide.columns,
        "total_cost_usd": total.to_numpy(),
        "share_pct": (total / total.sum() * 100).to_numpy(),
        "mean_daily_usd": wide.mean().to_numpy(),
        "growth_pct": ((last / first - 1) * 100).to_numpy(),
    })
    return out.sort_values("total_cost_usd", ascending=False).reset_index(drop=True)


def adf_test(series, alpha: float = 0.05) -> dict:
    """Augmented Dickey-Fuller test. Null hypothesis: the series is NOT stationary."""
    values = np.asarray(series, dtype=float)
    with warnings.catch_warnings():
        # Newer statsmodels announce a future change to the return type; the tuple
        # form used here works on every supported version.
        warnings.simplefilter("ignore", FutureWarning)
        statistic, p_value, used_lag, n_obs, critical, _ = adfuller(values, autolag="AIC")
    return {
        "adf_statistic": float(statistic),
        "p_value": float(p_value),
        "used_lag": int(used_lag),
        "n_obs": int(n_obs),
        "critical_5pct": float(critical["5%"]),
        "is_stationary": bool(p_value < alpha),
    }


def stationarity_table(cost: pd.Series) -> pd.DataFrame:
    """ADF results for the level and for the differenced versions of a cost series."""
    s = pd.Series(np.asarray(cost, dtype=float))
    variants = [
        ("level", s),
        ("first difference (d=1)", s.diff().dropna()),
        ("seasonal difference (lag 7)", s.diff(7).dropna()),
        ("first + seasonal difference", s.diff().diff(7).dropna()),
    ]
    rows = []
    for name, values in variants:
        result = adf_test(values)
        result["series"] = name
        rows.append(result)
    columns = ["series", "adf_statistic", "p_value", "used_lag", "n_obs", "critical_5pct", "is_stationary"]
    return pd.DataFrame(rows)[columns]