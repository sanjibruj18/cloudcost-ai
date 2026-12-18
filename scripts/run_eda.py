"""Runs the exploratory analysis on the generated billing CSV.

Run from the project root:
    python scripts/run_eda.py
Figures and eda_summary.md are written to docs/figures/.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from data_generator.config import BILLING_FILENAME, RAW_DIR  # noqa: E402
from ml.analysis.eda import run_eda  # noqa: E402
from ml.preprocessing.validation import load_billing  # noqa: E402

OUT_DIR = ROOT / "docs" / "figures"


def main() -> None:
    billing, report = load_billing(RAW_DIR / BILLING_FILENAME)
    print(f"Loaded {report.stats['row_count']} rows, {report.stats['n_days']} days.")
    result = run_eda(billing, OUT_DIR)

    print("\nCost by service:")
    print(result["service_summary"].round(2).to_string(index=False))
    print("\nWeekday ratio to overall mean:")
    print(result["weekday_profile"].round(3).to_string(index=False))
    print("\nADF stationarity test (training period):")
    print(result["stationarity"].round(4).to_string(index=False))

    print("\nFiles written:")
    for path in list(result["figures"].values()) + [result["summary_path"]]:
        print(f"  {path.relative_to(ROOT)}")
    print("\nDONE")


if __name__ == "__main__":
    main()