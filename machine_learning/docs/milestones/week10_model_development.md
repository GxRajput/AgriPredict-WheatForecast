# Weeks 7-10: Baseline and candidate model development

Proposal task 5 (ML and data member). Date: 14 Dec 2026.

## Delivered

- Widened candidates to 23 models and baselines: linear, kernel, neighbour, tree, boosting,
  Gaussian process, MLP, quantile and simple baselines.
- Same selection rule for every model: rolling time-check error with 4 chronological folds
  inside train and validation. The test block is not used for selection.
- Metric tools: MAE, RMSE, MAPE, WAPE, bias, coverage and interval width.
- Final production refit on all labelled rows, including the newest quotes.
- Forecast engine: direct day-7 and day-30 ratio models, forecast dates counted from today,
  ratios clipped to the largest historical ratios.
- Key factors for the active forecast using one-at-a-time sensitivity on stored top features.

## Result at this milestone

- Best model for both 7-day and 30-day horizon: **Gradient Boosting**.
- Top 3 per horizon and all-model comparison stored in model metadata and reports.
- Honest note: 30-day accuracy is limited by sparse Layyah history; test metrics are reported
  as measured.
