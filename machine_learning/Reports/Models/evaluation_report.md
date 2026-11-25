# Model Evaluation Report

Target: Layyah Mandi wheat wholesale modal price (PKR per 40 kg).
All test numbers use the untouched final test period.

## Selected production models

- Horizon 7 days: **ridge** (validation MAE 165.914)
- Horizon 30 days: **hist_gradient_boosting** (validation MAE 125.733)

## Validation comparison (MAE, PKR per 40 kg)

### h7
- naive_last_price: MAE=243.333, n=12
- median_ratio: MAE=243.333, n=12
- ridge: MAE=165.914, n=12
- hist_gradient_boosting: MAE=187.934, n=12
- extra_trees: MAE=203.235, n=12

### h30
- naive_last_price: MAE=200.0, n=12
- median_ratio: MAE=228.987, n=12
- ridge: MAE=169.907, n=12
- hist_gradient_boosting: MAE=125.733, n=12
- extra_trees: MAE=175.249, n=12

## Untouched test period

### h7: MAE=96.503, RMSE=149.203, MAPE=2.333%, WAPE=2.288%, Directional accuracy=28.57%, n=15
### h30: MAE=486.436, RMSE=504.808, MAPE=10.05%, WAPE=10.064%, Directional accuracy=14.29%, n=15

## Test comparison across all candidates

| horizon | model | n | MAE | RMSE | MAPE_pct | sMAPE_pct | WAPE_pct | Directional_Accuracy_pct | Mean_Forecast_Bias |
|---|---|---|---|---|---|---|---|---|---|
| h7 | naive_last_price | 15 | 146.667 | 158.325 | 3.501 | 3.499 | 3.477 | 57.14 | -48.0 |
| h7 | median_ratio | 15 | 146.667 | 158.325 | 3.501 | 3.499 | 3.477 | 57.14 | -48.0 |
| h7 | ridge | 15 | 96.503 | 149.203 | 2.333 | 2.276 | 2.288 | 28.57 | 54.134 |
| h7 | hist_gradient_boosting | 15 | 142.079 | 158.269 | 3.377 | 3.384 | 3.368 | 28.57 | -49.668 |
| h7 | extra_trees | 15 | 115.339 | 157.505 | 2.767 | 2.723 | 2.734 | 28.57 | 13.513 |
| h30 | naive_last_price | 15 | 662.667 | 671.337 | 13.704 | 14.741 | 13.71 | 42.86 | -662.667 |
| h30 | median_ratio | 15 | 694.749 | 702.918 | 14.367 | 15.509 | 14.374 | 42.86 | -694.749 |
| h30 | ridge | 15 | 275.219 | 293.539 | 5.683 | 5.873 | 5.694 | 14.29 | -275.219 |
| h30 | hist_gradient_boosting | 15 | 486.436 | 504.808 | 10.05 | 10.625 | 10.064 | 14.29 | -486.436 |
| h30 | extra_trees | 15 | 326.032 | 349.389 | 6.735 | 7.006 | 6.745 | 7.14 | -326.032 |

## Forecast path evaluation (selected production models, test origins)

```json
{
  "n_path_points": 450,
  "path_MAE": 257.713,
  "day_7_MAE": 96.501,
  "day_7_n": 15,
  "day_30_MAE": 486.436,
  "day_30_n": 15,
  "per_lead_MAE": {
    "1": 37.42,
    "2": 67.74,
    "3": 83.72,
    "4": 83.23,
    "5": 85.18,
    "6": 92.68,
    "7": 96.5,
    "8": 102.35,
    "9": 100.65,
    "10": 100.28,
    "11": 131.92,
    "12": 165.15,
    "13": 195.19,
    "14": 220.77,
    "15": 251.05,
    "16": 260.05,
    "17": 269.38,
    "18": 308.24,
    "19": 337.08,
    "20": 360.58,
    "21": 376.09,
    "22": 402.25,
    "23": 409.76,
    "24": 402.59,
    "25": 427.43,
    "26": 450.04,
    "27": 464.94,
    "28": 479.65,
    "29": 483.05,
    "30": 486.44
  }
}
```

Note: forecasts are direct ratio models (future price / current price) evaluated at every test origin.
SARIMAX was screened out: official AMIS Layyah reporting is too sparse and irregular for a stable continuous daily statistical model.
Validation and test sets contain only genuine verified observations, so sample sizes are small and are reported with every metric.
