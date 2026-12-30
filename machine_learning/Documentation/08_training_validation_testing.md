# 08. Training, Validation and Testing

Code: `Machine_Learning/Training/train.py`.
Run: `RUN_TRAINING.bat` or `.venv\Scripts\python.exe Machine_Learning\Training\train.py`.
Duration on this laptop: about 16 seconds.

## Split (chronological, segment-aware, no shuffle)

| Split | Dates | Observations | Purpose |
|---|---|---|---|
| Training | 2007-05-09 .. 2026-08-24 | 182 | Fit models, tune on validation |
| Validation | 2026-08-25 .. 2026-09-08 | 12 | Select the best model per horizon |
| Test (untouched) | 2026-09-09 .. 2026-09-26 | 15 | Final evaluation, used once |
| Live-only rows | after 2026-09-27 | 26 | Used only by the forecast engine; no labels yet |

Why the split is not simply "last 180 days": the 2026 block has no verified observations between
2026-01-01 and 2026-06-29 (collection is incomplete), and 30-day labels need later observations.
The split rule picks the last labelled part of the newest dense block for testing, and the last
observations of the earlier part of that block for validation. Test labels never entered model
selection.

## Label construction

- 7-day label: first genuine observation on or after day 7, within 5 extra days.
- 30-day label: first genuine observation on or after day 30, within 7 extra days.
- Training rows whose label window would cross into validation are dropped (leakage guard).
- Missing labels are never filled with a model output.

## Validation results (MAE, PKR per 40 kg, n=12)

| Model | 7-day | 30-day |
|---|---|---|
| Naive last price | 243.33 | 200.00 |
| Median ratio | 243.33 | 228.99 |
| **Ridge** | **165.91** | 169.91 |
| HistGradientBoosting | 187.93 | **125.73** |
| ExtraTrees | 203.24 | 175.25 |

Winner 7-day: Ridge (alpha 10). Winner 30-day: HistGradientBoosting.

## Untouched test results (n=15)

| Horizon | Model | MAE | RMSE | MAPE | sMAPE | WAPE | R2 | Directional accuracy | Bias |
|---|---|---|---|---|---|---|---|---|---|
| 7 days | Ridge | 96.50 | 149.20 | 2.33% | 2.28% | 2.29% | -1.35 | 28.57% | +54.13 |
| 30 days | HistGB | 486.44 | 504.81 | 10.05% | 10.63% | 10.06% | -129.31 | 14.29% | -486.44 |

Interpretation:
- The 7-day model tracks the price level well in MAE/MAPE terms on this 15-observation test.
- The 30-day model is weak: it systematically under-predicts by about 486 PKR/40kg, and R2 is
  negative. On this small test set it does not beat the naive baseline in directional accuracy.
  This is reported as a real limitation.
- Directional accuracy is low because the test period is short and mostly one-directional;
  predicting the exact direction of a nearly flat series is hard.

## Test comparison across all candidates

`Machine_Learning/Evaluation/Comparison/model_comparison_test.csv`:

| Horizon | Model | n | MAE | RMSE | MAPE | WAPE |
|---|---|---|---|---|---|---|
| 7 | naive_last_price | 15 | 146.67 | 158.33 | 3.50% | 3.48% |
| 7 | ridge | 15 | 96.50 | 149.20 | 2.33% | 2.29% |
| 7 | extra_trees | 15 | 115.34 | 157.51 | 2.77% | 2.73% |
| 7 | hist_gradient_boosting | 15 | 142.08 | 158.27 | 3.38% | 3.37% |
| 30 | naive_last_price | 15 | 662.67 | 671.34 | 13.70% | 13.71% |
| 30 | ridge | 15 | 275.22 | 293.54 | 5.68% | 5.69% |
| 30 | extra_trees | 15 | 326.03 | 349.39 | 6.74% | 6.75% |
| 30 | hist_gradient_boosting | 15 | 486.44 | 504.81 | 10.05% | 10.06% |

Honest note: on the test set, Ridge would have been better for 30 days. But it was not the
validation winner, and the rule was locked before test evaluation. Changing the winner after
seeing the test set would be test-set leakage. The correct response is more data and a better
validation period, not a post-hoc switch.

## Path backtest

`Machine_Learning/Evaluation/Metrics/path_metrics.json` and
`Evaluation/Backtesting/test_path_predictions.csv` include every lead day 1-30 for each test
origin. Test origins after 2026-08-27 (for 30-day paths) exist, but the number of fully labelled
path points is limited by sparse reporting. Values are saved as computed.

## Artifacts

- `Machine_Learning/Models/Production/ridge_h7.joblib`
- `Machine_Learning/Models/Production/hist_gradient_boosting_h30.joblib`
- `Machine_Learning/Models/Production/active_model.json`
- `Machine_Learning/Models/Production/production_config.json`
- `Machine_Learning/Data/Metadata/production_model_card.json`
- `Machine_Learning/Models/Model_01|Model_02|Model_03/` copies for the report

## Re-training advice

Retrain after collecting substantially more genuine observations, or when monitoring reports
error growth above 1.5x the validation MAE with at least 5 evaluated forecasts. Never retrain
just to chase one test number.
