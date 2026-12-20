# Model comparison: baseline, Linear Regression, SARIMA, LSTM (Steps 6, 7A and 7B)

Synthetic data, simulated USD per day. Task: one-day-ahead forecast of the daily total cost.
Every model sees the actual costs of earlier days only, never the cost of the day it predicts.

| Part | Rows | Period |
|---|---|---|
| fit (learn) | 491 | 2024-01-08 to 2025-05-12 |
| validation (choices) | 87 | 2025-05-13 to 2025-08-07 |
| train (refit for the final result) | 578 | 2024-01-08 to 2025-08-07 |
| test (scored once) | 145 | 2025-08-08 to 2025-12-30 |

Choices made on the validation slice (lowest validation MAE):
- LSTM family: **lstm_16**
- best model overall on validation: **linear_regression**

## Validation metrics (fitted on `fit`)
| model | mae | rmse | mape | wape |
|---|---|---|---|---|
| seasonal_naive | 5.293 | 10.465 | 3.743 | 3.971 |
| linear_regression | 3.814 | 7.957 | 2.653 | 2.861 |
| sarima_011_011_7 | 3.948 | 7.973 | 2.812 | 2.962 |
| lstm_16 | 4.750 | 8.608 | 3.310 | 3.563 |
| lstm_32 | 5.570 | 9.245 | 3.960 | 4.179 |

## Test metrics (fitted on `train`, scored once)
| model | mae | rmse | mape | wape |
|---|---|---|---|---|
| seasonal_naive | 6.893 | 14.913 | 4.744 | 4.889 |
| linear_regression | 5.627 | 11.303 | 3.744 | 3.991 |
| sarima_011_011_7 | 5.127 | 10.998 | 3.421 | 3.637 |
| lstm_16 | 9.195 | 14.716 | 6.088 | 6.522 |
| lstm_32 | 9.509 | 15.232 | 6.311 | 6.745 |

## Test MAE improvement over the baseline `seasonal_naive`
| model | test_mae_improvement_vs_baseline_pct |
|---|---|
| seasonal_naive | 0.0 |
| linear_regression | 18.4 |
| sarima_011_011_7 | 25.6 |
| lstm_16 | -33.4 |
| lstm_32 | -37.9 |

## Diagnostic: test metrics without the injected-spike days
The headline result includes the injected spikes, which no model can predict.
| model | days | mae | rmse | mape | wape |
|---|---|---|---|---|---|
| seasonal_naive | 142 | 5.728 | 11.152 | 4.176 | 4.088 |
| linear_regression | 142 | 4.473 | 5.504 | 3.181 | 3.193 |
| sarima_011_011_7 | 142 | 3.954 | 4.801 | 2.845 | 2.822 |
| lstm_16 | 142 | 8.054 | 10.385 | 5.548 | 5.749 |
| lstm_32 | 142 | 8.364 | 10.964 | 5.773 | 5.970 |

## LSTM settings and training (final fit on `train`)
| model | window | units | epochs_run | best_epoch | holdout_mae_usd |
|---|---|---|---|---|---|
| lstm_16 | 14 | 16 | 22 | 7 | 4.59 |
| lstm_32 | 14 | 32 | 39 | 24 | 4.06 |
