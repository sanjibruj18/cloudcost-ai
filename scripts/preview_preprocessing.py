"""Runs the whole preprocessing pipeline on the generated CSV and prints a summary.

Run from the project root:
    python scripts/preview_preprocessing.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from data_generator.config import BILLING_FILENAME, RAW_DIR  # noqa: E402
from ml.preprocessing.aggregation import daily_anomaly_flags, daily_by_service, daily_total  # noqa: E402
from ml.preprocessing.features import make_features  # noqa: E402
from ml.preprocessing.split import chronological_split  # noqa: E402
from ml.preprocessing.validation import load_billing  # noqa: E402


def main() -> None:
    path = RAW_DIR / BILLING_FILENAME
    billing, report = load_billing(path)
    print(f"File: {path.name}")
    print(f"Valid: {report.is_valid} | errors: {len(report.errors)} | warnings: {len(report.warnings)}")
    print(f"Rows: {report.stats['row_count']} | days: {report.stats['n_days']} "
          f"| {report.stats['date_min']} to {report.stats['date_max']}")
    print(f"Services: {', '.join(report.stats['services'])}")

    daily = daily_total(billing)
    by_service = daily_by_service(billing)
    flags = daily_anomaly_flags(billing)
    print(f"\nDaily totals: {len(daily)} rows | by-service table: {by_service.shape}")
    print(f"Days containing an injected spike: {int(flags.sum())}")

    features = make_features(daily)
    print(f"\nFeature table: {len(features)} usable days "
          f"({features['date'].iloc[0].date()} to {features['date'].iloc[-1].date()})")
    print(features.head(3).to_string(index=False))

    split = chronological_split(features)
    print("\nChronological split:")
    for name in ("train", "fit", "validation", "test"):
        part = getattr(split, name)
        print(f"  {name:<11} {len(part):>4} rows  "
              f"{part['date'].iloc[0].date()} to {part['date'].iloc[-1].date()}")
    print("\nDONE")


if __name__ == "__main__":
    main()