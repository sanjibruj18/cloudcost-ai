"""Written comparison of all evaluated models (used from Step 7 onwards)."""
from pathlib import Path
from typing import Optional

import pandas as pd

from ml.forecasting.evaluate import EvaluationResult
from ml.forecasting.reporting import _markdown_table


def write_comparison_markdown(
    result: EvaluationResult,
    path,
    baseline: str,
    selected: dict,
    fit_info: Optional[pd.DataFrame] = None,
    excluding_spikes: Optional[pd.DataFrame] = None,
    title: str = "Model comparison",
) -> Path:
    """`selected` maps a family name to the model chosen on the validation slice."""
    split = result.split
    improvement = result.improvement_vs(baseline)
    improvement_table = pd.DataFrame({
        "model": list(improvement), "test_mae_improvement_vs_baseline_pct": list(improvement.values()),
    })
    best_overall = result.best_on_validation()
    parts = [
        f"# {title}",
        "",
        "Synthetic data, simulated USD per day. Task: one-day-ahead forecast of the daily total cost.",
        "Every model sees the actual costs of earlier days only, never the cost of the day it predicts.",
        "",
        "| Part | Rows | Period |", "|---|---|---|",
        f"| fit (learn) | {len(split.fit)} | {split.fit['date'].iloc[0].date()} to {split.fit['date'].iloc[-1].date()} |",
        f"| validation (choices) | {len(split.validation)} | {split.validation['date'].iloc[0].date()} to {split.validation['date'].iloc[-1].date()} |",
        f"| train (refit for the final result) | {len(split.train)} | {split.train['date'].iloc[0].date()} to {split.train['date'].iloc[-1].date()} |",
        f"| test (scored once) | {len(split.test)} | {split.test['date'].iloc[0].date()} to {split.test['date'].iloc[-1].date()} |",
        "",
        "Choices made on the validation slice (lowest validation MAE):",
        *[f"- {family}: **{name}**" for family, name in selected.items()],
        f"- best model overall on validation: **{best_overall}**",
        "",
        "## Validation metrics (fitted on `fit`)",
        _markdown_table(result.metrics_table("validation")),
        "",
        "## Test metrics (fitted on `train`, scored once)",
        _markdown_table(result.metrics_table("test")),
        "",
        f"## Test MAE improvement over the baseline `{baseline}`",
        _markdown_table(improvement_table, 1),
        "",
    ]
    if fit_info is not None:
        parts += ["## ARIMA / SARIMA settings and fit (final fit on `train`)", _markdown_table(fit_info, 1), ""]
    if excluding_spikes is not None:
        parts += [
            "## Diagnostic: test metrics without the injected-spike days",
            "The headline result includes the injected spikes, which no model can predict.",
            _markdown_table(excluding_spikes),
            "",
        ]
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(parts), encoding="utf-8")
    return path