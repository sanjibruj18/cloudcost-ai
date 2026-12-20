# Model comparison: baseline, Linear Regression, ARIMA/SARIMA (Steps 6 and 7A)

Synthetic data, simulated USD per day. Task: one-day-ahead forecast of the daily total cost.
Every model sees the actual costs of earlier days only, never the cost of the day it predicts.

| Part | Rows | Period |
|---|---|---|
| fit (learn) | 491 | 2024-01-08 to 2025-05-12 |
| validation (choices) | 87 | 2025-05-13 to 2025-08-07 |
| train (refit for the final result) | 578 | 2024-01-08 to 2025-08-07 |
| test (scored once) | 145 | 2025-08-08 to 2025-12-30 |

Choices made on the validation slice (lowest validation MAE):
- ARIMA family: **sarima_011_011_7**
- best model overall on validation: **linear_regression**

## Validation metrics (fitted on `fit`)
| model | mae | rmse | mape | wape |
|---|---|---|---|---|
| seasonal_naive | 5.293 | 10.465 | 3.743 | 3.971 |
| linear_regression | 3.814 | 7.957 | 2.653 | 2.861 |
| arima_212 | 8.070 | 11.381 | 6.013 | 6.054 |
| sarima_011_011_7 | 3.948 | 7.973 | 2.812 | 2.962 |
| sarima_111_011_7 | 3.950 | 7.967 | 2.813 | 2.964 |
| sarima_111_111_7 | 3.990 | 7.995 | 2.844 | 2.994 |
| sarima_212_111_7 | 3.999 | 8.017 | 2.855 | 3.000 |

## Test metrics (fitted on `train`, scored once)
| model | mae | rmse | mape | wape |
|---|---|---|---|---|
| seasonal_naive | 6.893 | 14.913 | 4.744 | 4.889 |
| linear_regression | 5.627 | 11.303 | 3.744 | 3.991 |
| arima_212 | 10.246 | 14.778 | 7.255 | 7.268 |
| sarima_011_011_7 | 5.127 | 10.998 | 3.421 | 3.637 |
| sarima_111_011_7 | 5.166 | 11.036 | 3.452 | 3.664 |
| sarima_111_111_7 | 5.192 | 11.040 | 3.471 | 3.683 |
| sarima_212_111_7 | 5.279 | 11.075 | 3.523 | 3.745 |

## Test MAE improvement over the baseline `seasonal_naive`
| model | test_mae_improvement_vs_baseline_pct |
|---|---|
| seasonal_naive | 0.0 |
| linear_regression | 18.4 |
| arima_212 | -48.6 |
| sarima_011_011_7 | 25.6 |
| sarima_111_011_7 | 25.1 |
| sarima_111_111_7 | 24.7 |
| sarima_212_111_7 | 23.4 |

## ARIMA / SARIMA settings and fit (final fit on `train`)
| model | order | seasonal_order | aic | converged | fit_warnings |
|---|---|---|---|---|---|
| arima_212 | (2, 1, 2) | (0, 0, 0, 0) | 4347.8 | True | 1 |
| sarima_011_011_7 | (0, 1, 1) | (0, 1, 1, 7) | 3813.8 | True | 0 |
| sarima_111_011_7 | (1, 1, 1) | (0, 1, 1, 7) | 3815.3 | True | 0 |
| sarima_111_111_7 | (1, 1, 1) | (1, 1, 1, 7) | 3816.9 | True | 0 |
| sarima_212_111_7 | (2, 1, 2) | (1, 1, 1, 7) | 3819.0 | True | 0 |

## Diagnostic: test metrics without the injected-spike days
The headline result includes the injected spikes, which no model can predict.
| model | days | mae | rmse | mape | wape |
|---|---|---|---|---|---|
| seasonal_naive | 142 | 5.728 | 11.152 | 4.176 | 4.088 |
| linear_regression | 142 | 4.473 | 5.504 | 3.181 | 3.193 |
| arima_212 | 142 | 9.317 | 11.952 | 6.828 | 6.650 |
| sarima_011_011_7 | 142 | 3.954 | 4.801 | 2.845 | 2.822 |
| sarima_111_011_7 | 142 | 3.993 | 4.888 | 2.877 | 2.850 |
| sarima_111_111_7 | 142 | 4.020 | 4.915 | 2.896 | 2.869 |
| sarima_212_111_7 | 142 | 4.112 | 5.059 | 2.950 | 2.935 |
