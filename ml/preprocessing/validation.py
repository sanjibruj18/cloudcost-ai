"""Loading, validating and cleaning billing data.

The same functions will be used by the upload endpoint in the backend, so the
error messages are written for end users.
"""
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

REQUIRED_COLUMNS = ["date", "service", "usage_units", "cost_usd", "region", "environment"]
OPTIONAL_COLUMNS = ["dataset_type", "is_injected_anomaly"]
MIN_DAYS = 30        # forecasting needs at least this many daily observations
MAX_LISTED = 5       # how many example rows/dates to show in a message

_TRUE_TEXT = {"true": True, "1": True, "false": False, "0": False}


@dataclass
class ValidationReport:
    """Result of validating a billing file."""
    errors: list = field(default_factory=list)
    warnings: list = field(default_factory=list)
    stats: dict = field(default_factory=dict)

    @property
    def is_valid(self) -> bool:
        return not self.errors

    def to_dict(self) -> dict:
        return {
            "is_valid": self.is_valid,
            "errors": list(self.errors),
            "warnings": list(self.warnings),
            "stats": dict(self.stats),
        }


class BillingValidationError(ValueError):
    """Raised when a billing file cannot be accepted. Carries the full report."""

    def __init__(self, report: ValidationReport):
        super().__init__("; ".join(report.errors))
        self.report = report


def _row_numbers(mask: pd.Series) -> str:
    """Spreadsheet-style row numbers (header is row 1) for the first bad rows."""
    rows = np.flatnonzero(mask.to_numpy()) + 2
    shown = ", ".join(str(r) for r in rows[:MAX_LISTED])
    return shown + (", ..." if len(rows) > MAX_LISTED else "")


def _parse_bool(series: pd.Series) -> pd.Series:
    """Map True/False/true/false/1/0 to booleans; anything else becomes NaN."""
    return series.map(lambda v: _TRUE_TEXT.get(str(v).strip().lower()))


def _parse_dates(series: pd.Series) -> pd.Series:
    return pd.to_datetime(series, format="ISO8601", errors="coerce")


def validate_billing(df: pd.DataFrame) -> ValidationReport:
    """Check a raw billing DataFrame. Never modifies it."""
    report = ValidationReport()
    stats = {
        "row_count": 0, "date_min": None, "date_max": None, "n_days": 0,
        "n_services": 0, "services": [], "duplicate_rows": 0,
        "missing_days": 0, "zero_cost_rows": 0,
    }
    report.stats = stats

    if df is None or len(df) == 0:
        report.errors.append("The file has no data rows.")
        return report
    stats["row_count"] = int(len(df))

    missing_cols = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing_cols:
        report.errors.append("Missing required column(s): " + ", ".join(missing_cols) + ".")
        return report

    # --- dates -------------------------------------------------------------
    dates = _parse_dates(df["date"])
    bad_date = dates.isna()
    if bad_date.any():
        report.errors.append(
            f"{int(bad_date.sum())} row(s) have a missing or invalid date "
            f"(expected YYYY-MM-DD). Rows: {_row_numbers(bad_date)}."
        )

    # --- numeric columns ---------------------------------------------------
    for col in ("cost_usd", "usage_units"):
        numbers = pd.to_numeric(df[col], errors="coerce")
        bad = numbers.isna() | ~np.isfinite(numbers.to_numpy(dtype=float, na_value=np.nan))
        if bad.any():
            report.errors.append(
                f"{int(bad.sum())} row(s) have a missing or non-numeric '{col}'. "
                f"Rows: {_row_numbers(bad)}."
            )
            continue
        negative = numbers < 0
        if negative.any():
            report.errors.append(
                f"{int(negative.sum())} row(s) have a negative '{col}'. Credits and refunds "
                f"must be handled before upload. Rows: {_row_numbers(negative)}."
            )
        if col == "cost_usd":
            zero = int((numbers == 0).sum())
            stats["zero_cost_rows"] = zero
            if zero:
                report.warnings.append(
                    f"{zero} row(s) have zero cost. MAPE is unreliable with zero costs; "
                    f"WAPE should be used."
                )

    # --- text columns --------------------------------------------------------
    for col in ("service", "region", "environment"):
        blank = df[col].isna() | (df[col].astype(str).str.strip() == "")
        if blank.any():
            report.errors.append(
                f"{int(blank.sum())} row(s) have a missing '{col}'. Rows: {_row_numbers(blank)}."
            )

    # --- optional columns ----------------------------------------------------
    if "is_injected_anomaly" in df.columns:
        if _parse_bool(df["is_injected_anomaly"]).isna().any():
            report.errors.append(
                "Column 'is_injected_anomaly' must contain only True/False values."
            )

    # --- structure checks (need valid dates and services) -------------------------
    usable = ~bad_date & df["service"].notna()
    if usable.any():
        valid_dates = dates[usable]
        keys = pd.DataFrame({"date": valid_dates, "service": df.loc[usable, "service"].astype(str)})
        duplicates = int(keys.duplicated().sum())
        stats["duplicate_rows"] = duplicates
        if duplicates:
            report.errors.append(
                f"{duplicates} duplicate (date, service) row(s) found. "
                f"Each service may appear once per day."
            )

        unique_days = pd.DatetimeIndex(valid_dates.unique()).sort_values()
        stats["date_min"] = unique_days[0].strftime("%Y-%m-%d")
        stats["date_max"] = unique_days[-1].strftime("%Y-%m-%d")
        stats["n_days"] = int(len(unique_days))
        services = sorted(keys["service"].unique())
        stats["services"] = services
        stats["n_services"] = len(services)

        full_range = pd.date_range(unique_days[0], unique_days[-1], freq="D")
        gaps = full_range.difference(unique_days)
        stats["missing_days"] = int(len(gaps))
        if len(gaps):
            examples = ", ".join(d.strftime("%Y-%m-%d") for d in gaps[:MAX_LISTED])
            more = ", ..." if len(gaps) > MAX_LISTED else ""
            report.errors.append(
                f"{len(gaps)} day(s) are missing between {stats['date_min']} and "
                f"{stats['date_max']} (e.g. {examples}{more}). Forecasting needs one "
                f"continuous daily series."
            )

        if stats["n_days"] < MIN_DAYS:
            report.errors.append(
                f"Only {stats['n_days']} day(s) of data; at least {MIN_DAYS} are required."
            )

        per_service_days = keys.drop_duplicates().groupby("service")["date"].nunique()
        short = per_service_days[per_service_days < stats["n_days"]]
        for service, n in short.items():
            report.warnings.append(
                f"Service '{service}' has data on only {n} of {stats['n_days']} days."
            )

    return report


def clean_billing(df: pd.DataFrame) -> pd.DataFrame:
    """Return a typed, sorted copy. Call only after validate_billing passed.

    Dates become datetime64, numbers become float, text is stripped, and columns
    outside the data contract are dropped.
    """
    columns = REQUIRED_COLUMNS + [c for c in OPTIONAL_COLUMNS if c in df.columns]
    out = df[columns].copy()
    out["date"] = _parse_dates(out["date"])
    out["cost_usd"] = pd.to_numeric(out["cost_usd"]).astype(float)
    out["usage_units"] = pd.to_numeric(out["usage_units"]).astype(float)
    for col in ("service", "region", "environment"):
        out[col] = out[col].astype(str).str.strip()
    if "is_injected_anomaly" in out.columns:
        out["is_injected_anomaly"] = _parse_bool(out["is_injected_anomaly"]).astype(bool)
    return out.sort_values(["date", "service"], kind="stable").reset_index(drop=True)


def load_billing(source):
    """Read a billing CSV (path or file-like object), validate and clean it.

    Returns (clean_dataframe, validation_report).
    Raises BillingValidationError if the file is not acceptable.
    """
    try:
        raw = pd.read_csv(source)
    except Exception as exc:  # unreadable or empty file
        report = ValidationReport(errors=[f"Could not read the file as CSV: {exc}"])
        raise BillingValidationError(report) from exc

    report = validate_billing(raw)
    if not report.is_valid:
        raise BillingValidationError(report)
    return clean_billing(raw), report