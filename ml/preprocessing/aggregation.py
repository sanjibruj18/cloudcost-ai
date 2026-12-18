"""Aggregate clean billing rows into daily series."""
import pandas as pd


def daily_total(billing: pd.DataFrame) -> pd.DataFrame:
    """One row per date: columns [date, cost_usd] (sum over all services)."""
    out = billing.groupby("date", as_index=False)["cost_usd"].sum()
    return out.sort_values("date").reset_index(drop=True)


def daily_by_service(billing: pd.DataFrame, value: str = "cost_usd") -> pd.DataFrame:
    """Wide table: index = date, one column per service."""
    wide = billing.pivot_table(
        index="date", columns="service", values=value, aggfunc="sum", fill_value=0.0
    )
    wide.columns.name = None
    return wide.sort_index()


def daily_anomaly_flags(billing: pd.DataFrame) -> pd.Series:
    """True for a date if any service was labelled as an injected anomaly.

    Only for evaluation. Requires the optional is_injected_anomaly column.
    """
    if "is_injected_anomaly" not in billing.columns:
        raise KeyError("The data has no 'is_injected_anomaly' column.")
    return billing.groupby("date")["is_injected_anomaly"].any().sort_index()