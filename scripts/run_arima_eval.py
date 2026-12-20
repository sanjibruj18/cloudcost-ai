"""Evaluates the baseline, Linear Regression and ARIMA/SARIMA models on one test set.

Run from the project root:
    python scripts/run_arima_eval.py
Figures and arima_results.md are written to docs/figures/.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402

from data_generator.config import BILLING_FILENAME, RAW_DIR  # noqa: E402
from ml.forecasting.arima import candidate_arima_models  # noqa: E402
from ml.forecasting.comparison import write_comparison_markdown  # noqa: E402
from ml.forecasting.evaluate import evaluate_models  # noqa: E402
from ml.forecasting.models import LinearRegressionForecaster, SeasonalNaive  # noqa: E402
from ml.forecasting.reporting import (  # noqa: E402
    metrics_excluding_dates,
    plot_mae_comparison,
    plot_test_predictions,
)
from ml.preprocessing.aggregation import daily_anomaly_flags, daily_total  # noqa: E402
from ml.preprocessing.features import make_features  # noqa: E402
from ml.preprocessing.validation import load_billing  # noqa: E402

OUT_DIR = ROOT / "docs" / "figures"
BASELINE = "seasonal_naive"


def main() -> None:
    billing, report = load_billing(RAW_DIR / BILLING_FILENAME)
    features = make_features(daily_total(billing))

    arima_models = candidate_arima_models()
    models = {
        BASELINE: SeasonalNaive(),
        # the variant chosen on the validation slice in Step 6
        "linear_regression": LinearRegressionForecaster("onehot", "linear_regression"),
        **arima_models,
    }
    result = evaluate_models(features, models)
    split = result.split

    print(f"Rows: fit {len(split.fit)} | validation {len(split.validation)} | "
          f"train {len(split.train)} | test {len(split.test)}")
    print(f"Test period: {split.test['date'].iloc[0].date()} to {split.test['date'].iloc[-1].date()}")

    pd.set_option("display.width", 200)
    print("\nVALIDATION metrics (fitted on 'fit'):")
    print(result.metrics_table("validation").round(3).to_string(index=False))

    selected_arima = result.best_on_validation(list(arima_models))
    best_overall = result.best_on_validation()
    print(f"\nARIMA-family model chosen on the validation slice: {selected_arima}")
    print(f"Best model overall on the validation slice:        {best_overall}")

    print("\nTEST metrics (fitted on 'train', scored once):")
    print(result.metrics_table("test").round(3).to_string(index=False))

    print(f"\nTest MAE improvement over {BASELINE}:")
    for name, value in result.improvement_vs(BASELINE).items():
        print(f"  {name:<20} {value:6.1f}%")

    fit_info = pd.DataFrame([model.summary_row() for model in arima_models.values()])
    print("\nARIMA / SARIMA settings and fit (final fit on 'train'):")
    print(fit_info.round(1).to_string(index=False))

    flags = daily_anomaly_flags(billing)
    spike_dates = flags[flags].index
    excluding = metrics_excluding_dates(result, spike_dates)
    print("\nDIAGNOSTIC: test metrics without the injected-spike days:")
    print(excluding.round(3).to_string(index=False))

    shown = [BASELINE, "linear_regression", selected_arima]
    paths = [
        plot_test_predictions(result, OUT_DIR / "arima_test_predictions.png", shown, spike_dates),
        plot_mae_comparison(result, OUT_DIR / "model_mae_comparison.png"),
        write_comparison_markdown(
            result, OUT_DIR / "arima_results.md", BASELINE,
            {"ARIMA family": selected_arima}, fit_info, excluding,
            title="Model comparison: baseline, Linear Regression, ARIMA/SARIMA (Steps 6 and 7A)",
        ),
    ]
    print("\nFiles written:")
    for path in paths:
        print(f"  {path.relative_to(ROOT)}")
    print("\nDONE")


if __name__ == "__main__":
    main()