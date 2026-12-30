# 09. Evaluation Reports (7-day, 30-day, comparison, resources)

Source files (all real outputs):
- `Machine_Learning/Evaluation/Metrics/validation_results.json`
- `Machine_Learning/Evaluation/Metrics/test_metrics.json`
- `Machine_Learning/Evaluation/Metrics/comparison_table.json`
- `Machine_Learning/Evaluation/Metrics/path_metrics.json`
- `Machine_Learning/Evaluation/Comparison/model_comparison_test.csv`
- `Machine_Learning/Evaluation/Graphs/actual_vs_predicted_h7.png`, `..._h30.png`
- `Machine_Learning/Evaluation/Residual_Analysis/*`
- `Machine_Learning/Evaluation/Seven_Days/`, `Thirty_Days/`
- `Reports/Models/evaluation_report.md`

## Metrics used and why

| Metric | Meaning | Why used |
|---|---|---|
| MAE | Mean absolute error in PKR/40kg | Easy to explain to a farmer: average rupee error |
| RMSE | Root mean squared error | Punishes large errors more |
| MAPE | Mean absolute percentage error | Scale-free, but undefined near zero (not an issue here) |
| sMAPE | Symmetric MAPE | Bounded percentage view |
| WAPE | Weighted absolute percentage error | Total error / total actual price |
| MASE | MAE divided by naive MAE | Beats "does it beat naive?" question |
| R2 | Coefficient of determination | Reported, negative values are shown honestly |
| Directional accuracy | Share of correct up/down direction | Trend usefulness |
| Mean forecast bias | Average (prediction - actual) | Shows systematic over/under prediction |
| PI coverage / width | Interval quality | Only meaningful with enough labelled forecasts; not yet available |

Classification metrics (accuracy, precision, recall, F1) are **not** used. This is continuous
price forecasting, not classification. No "95% accuracy" claim is made anywhere.

## 7-day forecast path

Test origins: 15 genuine observations, 2026-09-09 .. 2026-09-26.

- Endpoint MAE: 96.50 PKR/40kg, RMSE 149.20, MAPE 2.33%, WAPE 2.29%.
- Path MAE over lead days 1-7: about 37 (day 1) rising to 96.5 (day 7), computed in
  `path_metrics.json`.
- Model: Ridge with 26 scale-free features, alpha 10.

## 30-day forecast path

- Endpoint MAE: 486.44 PKR/40kg, RMSE 504.81, MAPE 10.05%.
- Bias: -486.44 (systematic under-prediction).
- Path MAE grows from about 37 at day 1 to about 486 at day 30.
- Model: HistGradientBoosting.
- This model is not production-grade. The naive baseline actually had a larger MAE (662.67) on
  this test set, so the model does beat naive, but it is still weak. More history is required.

## Model comparison (test set)

Full table in doc 08. Summary:
- 7-day: Ridge best (96.50), then ExtraTrees (115.34), then naive (146.67).
- 30-day: Ridge would be best (275.22), then ExtraTrees, then HistGB (486.44), then naive.
- The production 30-day model is HistGB because it won validation. The test-set result is
  reported, not hidden, and not used to change the locked selection.

## Backtesting

`Machine_Learning/Evaluation/Backtesting/test_path_predictions.csv` contains each test origin,
each lead day (1-30), the predicted price and the first genuine actual price inside the lead
window. `path_metrics.json` reports path MAE and per-lead MAE. Only genuine observations are
used as actuals.

## Resource and performance measurements

| Item | Value |
|---|---|
| Full training run | about 16 seconds on 4 logical CPUs |
| Test evaluation | part of the same run |
| Model artifact size | a few hundred KB each (see `Models/Production`) |
| Inference | milliseconds after imports; model load from disk once per request process |
| Peak RAM during training | well under 1 GB (dataset is 233 rows) |
| Local API | about 12 MB RSS plus scikit-learn (see `/api/v1/system/status`) |

Exact latency numbers are not claimed because they were not measured systematically with a
profiler. What was measured is the training duration from the actual log and the successful API
response times from the smoke test.

## Known evaluation limitations

- Test n = 15. Metrics on 15 points have wide uncertainty. Confidence intervals for MAE are not
  reported because they would need resampling and more data.
- Prediction interval coverage cannot be validated yet: there are no newly arrived observations
  to compare with saved forecast values.
- The series has only three dense blocks; results may not generalise to an unseen market regime.
