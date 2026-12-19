"""Evaluates the seasonal-naive baseline and Linear Regression on the generated billing CSV.

Run from the project root:
    python scripts/run_forecast_eval.py
Figures and forecast_results.md are written to docs/figures/.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402

from data_generator.config import BILLING_FILENAME, RAW_DIR  # noqa: E402
from ml.forecasting.evaluate import evaluate_models  # noqa: E402
from ml.forecasting.models import candidate_models  # noqa: E402
from ml.forecasting.reporting import (  # noqa: E402
    metrics_excluding_dates,
    plot_mae_comparison,
    plot_test_predictions,
    write_results_markdown,
)
from ml.preprocessing.aggregation import daily_anomaly_flags, daily_total  # noqa: E402
from ml.preprocessing.features import make_features  # noqa: E402
from ml.preprocessing.validation import load_billing  # noqa: E402

OUT_DIR = ROOT / "docs" / "figures"
BASELINE = "seasonal_naive"
LINEAR_VARIANTS = ["linear_regression_numeric", "linear_regression_onehot"]


def main() -> None:
    billing, report = load_billing(RAW_DIR / BILLING_FILENAME)
    features = make_features(daily_total(billing))
    result = evaluate_models(features, candidate_models())
    split = result.split

    print(f"Rows: fit {len(split.fit)} | validation {len(split.validation)} | "
          f"train {len(split.train)} | test {len(split.test)}")
    print(f"Test period: {split.test['date'].iloc[0].date()} to {split.test['date'].iloc[-1].date()}")

    pd.set_option("display.width", 200)
    print("\nVALIDATION metrics (fitted on 'fit'):")
    print(result.metrics_table("validation").round(3).to_string(index=False))

    selected = result.best_on_validation(LINEAR_VARIANTS)
    print(f"\nLinear Regression variant chosen on the validation slice: {selected}")

    print("\nTEST metrics (fitted on 'train', scored once):")
    print(result.metrics_table("test").round(3).to_string(index=False))

    print(f"\nTest MAE improvement over {BASELINE}:")
    for name, value in result.improvement_vs(BASELINE).items():
        print(f"  {name:<28} {value:6.1f}%")

    flags = daily_anomaly_flags(billing)
    spike_dates = flags[flags].index
    excluding = metrics_excluding_dates(result, spike_dates)
    print("\nDIAGNOSTIC: test metrics without the injected-spike days:")
    print(excluding.round(3).to_string(index=False))

    shown = [BASELINE, selected]
    paths = [
        plot_test_predictions(result, OUT_DIR / "forecast_test_predictions.png", shown, spike_dates),
        plot_mae_comparison(result, OUT_DIR / "forecast_mae_comparison.png"),
        write_results_markdown(result, OUT_DIR / "forecast_results.md", selected, BASELINE, excluding),
    ]
    print("\nFiles written:")
    for path in paths:
        print(f"  {path.relative_to(ROOT)}")
    print("\nDONE")


if __name__ == "__main__":
    main()