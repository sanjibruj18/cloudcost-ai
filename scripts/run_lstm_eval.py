"""Evaluates the baseline, Linear Regression, the chosen SARIMA and the LSTM models on one test set.

Run from the project root:
    python scripts/run_lstm_eval.py
Figures and lstm_results.md are written to docs/figures/.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402

from data_generator.config import BILLING_FILENAME, RAW_DIR  # noqa: E402
from ml.forecasting.arima import SarimaForecaster  # noqa: E402
from ml.forecasting.comparison import write_comparison_markdown  # noqa: E402
from ml.forecasting.evaluate import evaluate_models  # noqa: E402
from ml.forecasting.lstm import candidate_lstm_models  # noqa: E402
from ml.forecasting.models import LinearRegressionForecaster, SeasonalNaive  # noqa: E402
from ml.forecasting.reporting import (  # noqa: E402
    _markdown_table,
    metrics_excluding_dates,
    plot_mae_comparison,
    plot_test_predictions,
)
from ml.preprocessing.aggregation import daily_anomaly_flags, daily_total  # noqa: E402
from ml.preprocessing.features import make_features  # noqa: E402
from ml.preprocessing.validation import load_billing  # noqa: E402

OUT_DIR = ROOT / "docs" / "figures"
BASELINE = "seasonal_naive"
SARIMA_NAME = "sarima_011_011_7"      # the ARIMA-family model chosen on validation in Step 7A


def main() -> None:
    billing, report = load_billing(RAW_DIR / BILLING_FILENAME)
    features = make_features(daily_total(billing))

    lstm_models = candidate_lstm_models()
    models = {
        BASELINE: SeasonalNaive(),
        "linear_regression": LinearRegressionForecaster("onehot", "linear_regression"),
        SARIMA_NAME: SarimaForecaster((0, 1, 1), (0, 1, 1, 7), SARIMA_NAME),
        **lstm_models,
    }
    print("Training and scoring the models (the LSTMs take a few minutes) ...")
    result = evaluate_models(features, models)
    split = result.split

    print(f"Rows: fit {len(split.fit)} | validation {len(split.validation)} | "
          f"train {len(split.train)} | test {len(split.test)}")
    print(f"Test period: {split.test['date'].iloc[0].date()} to {split.test['date'].iloc[-1].date()}")

    pd.set_option("display.width", 200)
    print("\nVALIDATION metrics (fitted on 'fit'):")
    print(result.metrics_table("validation").round(3).to_string(index=False))

    selected_lstm = result.best_on_validation(list(lstm_models))
    best_overall = result.best_on_validation()
    print(f"\nLSTM size chosen on the validation slice: {selected_lstm}")
    print(f"Best model overall on the validation slice: {best_overall}")

    print("\nTEST metrics (fitted on 'train', scored once):")
    print(result.metrics_table("test").round(3).to_string(index=False))

    print(f"\nTest MAE improvement over {BASELINE}:")
    for name, value in result.improvement_vs(BASELINE).items():
        print(f"  {name:<20} {value:6.1f}%")

    lstm_info = pd.DataFrame([model.summary_row() for model in lstm_models.values()])
    print("\nLSTM settings and training (final fit on 'train'):")
    print(lstm_info.round(2).to_string(index=False))

    flags = daily_anomaly_flags(billing)
    spike_dates = flags[flags].index
    excluding = metrics_excluding_dates(result, spike_dates)
    print("\nDIAGNOSTIC: test metrics without the injected-spike days:")
    print(excluding.round(3).to_string(index=False))

    shown = [BASELINE, "linear_regression", SARIMA_NAME, selected_lstm]
    results_path = write_comparison_markdown(
        result, OUT_DIR / "lstm_results.md", BASELINE,
        {"LSTM family": selected_lstm}, None, excluding,
        title="Model comparison: baseline, Linear Regression, SARIMA, LSTM (Steps 6, 7A and 7B)",
    )
    extra = ["", "## LSTM settings and training (final fit on `train`)", _markdown_table(lstm_info, 2), ""]
    results_path.write_text(results_path.read_text(encoding="utf-8") + "\n".join(extra), encoding="utf-8")

    paths = [
        plot_test_predictions(result, OUT_DIR / "lstm_test_predictions.png", shown, spike_dates),
        plot_mae_comparison(result, OUT_DIR / "model_mae_comparison.png"),
        results_path,
    ]
    print("\nFiles written:")
    for path in paths:
        print(f"  {path.relative_to(ROOT)}")
    print("\nDONE")


if __name__ == "__main__":
    main()