"""Matplotlib figures for the exploratory analysis. Each function saves a PNG."""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # draw to files only; no window needed
import matplotlib.pyplot as plt  # noqa: E402
from statsmodels.graphics.tsaplots import plot_acf, plot_pacf  # noqa: E402

from ml.preprocessing.aggregation import daily_by_service  # noqa: E402

NOTE = "Synthetic data, simulated USD"
DPI = 150


def _save(fig, path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(path, dpi=DPI)
    plt.close(fig)
    return path


def plot_daily_trend(daily, path, spike_dates=None, test_start=None) -> Path:
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(daily["date"], daily["cost_usd"], color="#4c78a8", linewidth=0.9, label="Daily cost")
    ax.plot(daily["date"], daily["cost_usd"].rolling(7, min_periods=1).mean(),
            color="#f58518", linewidth=1.6, label="7-day average")
    if spike_dates is not None and len(spike_dates):
        marked = daily[daily["date"].isin(spike_dates)]
        ax.scatter(marked["date"], marked["cost_usd"], color="#e45756", zorder=3,
                   s=28, label="Days with injected spike")
    if test_start is not None:
        ax.axvline(test_start, color="grey", linestyle="--", linewidth=1)
        ax.text(test_start, ax.get_ylim()[1], " test period", va="top", fontsize=8, color="grey")
    ax.set_title(f"Daily total cloud cost ({NOTE})")
    ax.set_xlabel("Date")
    ax.set_ylabel("Cost (USD per day)")
    ax.legend(loc="upper left", fontsize=8)
    return _save(fig, path)


def plot_cost_by_service(summary, path) -> Path:
    fig, ax = plt.subplots(figsize=(7, 4))
    bars = ax.bar(summary["service"], summary["total_cost_usd"], color="#4c78a8")
    for bar, share in zip(bars, summary["share_pct"]):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height(), f"{share:.1f}%",
                ha="center", va="bottom", fontsize=9)
    ax.set_title(f"Total cost by service ({NOTE})")
    ax.set_ylabel("Total cost over 730 days (USD)")
    ax.set_ylim(0, summary["total_cost_usd"].max() * 1.12)
    return _save(fig, path)


def plot_service_trends(billing, path) -> Path:
    wide = daily_by_service(billing)
    fig, ax = plt.subplots(figsize=(10, 4))
    for service in wide.columns:
        ax.plot(wide.index, wide[service].rolling(7, min_periods=1).mean(), label=service)
    ax.set_title(f"Cost by service, 7-day average ({NOTE})")
    ax.set_xlabel("Date")
    ax.set_ylabel("Cost (USD per day)")
    ax.legend(fontsize=8)
    return _save(fig, path)


def plot_weekday_pattern(profile, path) -> Path:
    fig, ax = plt.subplots(figsize=(7, 4))
    colors = ["#4c78a8"] * 5 + ["#f58518"] * 2
    ax.bar(profile["weekday"], profile["mean_cost_usd"], color=colors)
    ax.set_title(f"Average daily cost by weekday ({NOTE})")
    ax.set_ylabel("Mean cost (USD per day)")
    return _save(fig, path)


def plot_monthly_pattern(table, path) -> Path:
    fig, ax = plt.subplots(figsize=(8, 4))
    for year in table.columns:
        ax.plot(table.index, table[year], marker="o", label=str(year))
    ax.set_xticks(range(1, 13))
    ax.set_title(f"Mean daily cost by calendar month ({NOTE})")
    ax.set_xlabel("Month")
    ax.set_ylabel("Mean cost (USD per day)")
    ax.legend(fontsize=8)
    return _save(fig, path)


def plot_acf_pacf(train_cost, path, lags: int = 28) -> Path:
    differenced = train_cost.diff().dropna()
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    plot_acf(differenced, lags=lags, ax=axes[0], title="ACF of first-differenced training cost")
    plot_pacf(differenced, lags=lags, ax=axes[1], method="ywm",
              title="PACF of first-differenced training cost")
    return _save(fig, path)