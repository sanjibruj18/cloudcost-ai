"""Builds the cost summary response from billing rows."""
from datetime import date
from typing import Optional

import pandas as pd

from backend.app.schemas.contract import (
    AvailableFilters,
    CostSummaryResponse,
    DailyCost,
    ServiceCost,
)


class InvalidRequest(ValueError):
    """The request parameters are not acceptable (becomes HTTP 422)."""


def build_cost_summary(
    df: pd.DataFrame,
    dataset: dict,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    service: Optional[str] = None,
    region: Optional[str] = None,
    environment: Optional[str] = None,
) -> CostSummaryResponse:
    """Summarise `df` (rows from load_billing_df) for a period and optional filters.

    The period is clamped to the dataset's dates. n_days counts CALENDAR days in the
    period; days with no matching rows have cost 0.0.
    """
    if start_date and end_date and start_date > end_date:
        raise InvalidRequest("start_date must not be after end_date.")

    first = date.fromisoformat(dataset["date_min"])
    last = date.fromisoformat(dataset["date_max"])
    start = max(start_date or first, first)
    end = min(end_date or last, last)
    if start > end:
        raise InvalidRequest(
            f"The requested period is outside the dataset's date range ({first} to {last})."
        )

    available = AvailableFilters(
        services=sorted(df["service"].unique()),
        regions=sorted(df["region"].unique()),
        environments=sorted(df["environment"].unique()),
    )
    for name, value, options in (
        ("service", service, available.services),
        ("region", region, available.regions),
        ("environment", environment, available.environments),
    ):
        if value is not None and value not in options:
            raise InvalidRequest(f"Unknown {name} '{value}'. Available: {', '.join(options)}.")

    mask = (df["date"] >= pd.Timestamp(start)) & (df["date"] <= pd.Timestamp(end))
    if service is not None:
        mask &= df["service"] == service
    if region is not None:
        mask &= df["region"] == region
    if environment is not None:
        mask &= df["environment"] == environment
    part = df[mask]

    days = pd.date_range(start, end, freq="D")
    daily = part.groupby("date")["cost_usd"].sum().reindex(days, fill_value=0.0)
    total = float(daily.sum())
    n_days = len(days)

    breakdown = []
    if total > 0:
        by_service = part.groupby("service")["cost_usd"].sum().sort_values(ascending=False, kind="stable")
        breakdown = [
            ServiceCost(
                service=str(name),
                total_cost_usd=round(float(value), 2),
                share_pct=round(float(value) / total * 100, 2),
            )
            for name, value in by_service.items()
        ]

    return CostSummaryResponse(
        dataset_id=dataset["dataset_id"],
        dataset_type=dataset["dataset_type"],
        start_date=start,
        end_date=end,
        n_days=n_days,
        total_cost_usd=round(total, 2),
        daily_average_usd=round(total / n_days, 2),
        service_breakdown=breakdown,
        daily_costs=[DailyCost(date=day.date(), cost_usd=round(float(v), 2)) for day, v in daily.items()],
        available_filters=available,
    )