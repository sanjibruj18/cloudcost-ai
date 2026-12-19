"""Fair evaluation of forecasting models on one chronological split.

Procedure (the same for every model):
  1. Fit on the `fit` part, predict the `validation` slice  -> validation metrics (for choices).
  2. Refit on all of `train`, predict the `test` set ONCE    -> test metrics (the reported result).
Predictions are made from feature tables that do not contain the target column.
"""
from dataclasses import dataclass, field

import pandas as pd

from ml.forecasting.metrics import compute_metrics
from ml.forecasting.models import TARGET
from ml.preprocessing.split import SplitResult, chronological_split


@dataclass
class ModelResult:
    name: str
    validation_metrics: dict
    test_metrics: dict
    test_predictions: pd.DataFrame      # columns: date, actual, predicted


@dataclass
class EvaluationResult:
    split: SplitResult
    models: dict = field(default_factory=dict)    # name -> ModelResult

    def metrics_table(self, which: str = "test") -> pd.DataFrame:
        """One row per model with MAE, RMSE, MAPE and WAPE (which: 'test' or 'validation')."""
        key = f"{which}_metrics"
        rows = []
        for name, result in self.models.items():
            rows.append({"model": name, **getattr(result, key)})
        return pd.DataFrame(rows)

    def improvement_vs(self, baseline: str, which: str = "test") -> dict:
        """Percent reduction of MAE compared with the baseline model (positive = better)."""
        key = f"{which}_metrics"
        base = getattr(self.models[baseline], key)["mae"]
        return {
            name: (base - getattr(result, key)["mae"]) / base * 100
            for name, result in self.models.items()
        }

    def best_on_validation(self, candidates=None) -> str:
        """Name of the candidate with the lowest validation MAE (the choice is made WITHOUT the test set)."""
        names = list(candidates) if candidates is not None else list(self.models)
        return min(names, key=lambda n: self.models[n].validation_metrics["mae"])


def _without_target(table: pd.DataFrame) -> pd.DataFrame:
    return table.drop(columns=[TARGET])


def _predict_frame(table: pd.DataFrame, predicted) -> pd.DataFrame:
    return pd.DataFrame({
        "date": table["date"].to_numpy(),
        "actual": table[TARGET].to_numpy(dtype=float),
        "predicted": predicted,
    })


def evaluate_models(features: pd.DataFrame, models: dict, split: SplitResult = None) -> EvaluationResult:
    """Evaluate every model in `models` (name -> object with fit/predict) on the same split."""
    split = split or chronological_split(features)
    result = EvaluationResult(split=split)

    for name, model in models.items():
        # 1. validation: learn from `fit` only
        model.fit(split.fit)
        validation_pred = model.predict(_without_target(split.validation))
        validation_metrics = compute_metrics(split.validation[TARGET], validation_pred)

        # 2. final: learn from all of `train`, score `test` once
        model.fit(split.train)
        test_pred = model.predict(_without_target(split.test))
        test_metrics = compute_metrics(split.test[TARGET], test_pred)

        result.models[name] = ModelResult(
            name=name,
            validation_metrics=validation_metrics,
            test_metrics=test_metrics,
            test_predictions=_predict_frame(split.test, test_pred),
        )
    return result