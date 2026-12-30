# 05. Preprocessing, Missing Values, Outliers and Feature Engineering

## Preprocessing steps (`Machine_Learning/Preprocessing/preprocess.py`)

1. Read verified observations from SQLite for Layyah market 16 and wheat commodity 1.
2. Apply the six quality rules (see doc 04). Quarantined rows are excluded.
3. Keep the genuine verified observations. Does not fill, interpolate or invent prices.
4. Build the monthly table (mean, median, min, max, count) and save it.
5. Build year-wise and month-wise coverage reports.
6. Build a segment-aware chronological split and save train/validation/test CSVs.
7. Write metadata: preprocessing summary, split summary, quality problems.

### Why no calendar filling

The first internal draft carried the last price forward to every calendar day. That creates fake
daily data for a market that does not report daily. It also mixes reporting gaps of months or
years into rolling features. The final design uses only real observation rows.

### Missing values

- Missing calendar days are not missing data errors. They are days when AMIS published no
  Layyah wheat quote (weekend, holiday, no trade, or not reported).
- Missing feature values (for example the first observation has no lag) are handled by median
  imputation fitted inside each model pipeline on training rows only.
- Missing quantity values are carried forward but only as one feature. They are not targets.
- Missing targets are allowed: a row is used for training only when its genuine future
  observation exists inside the split.

## Reporting segments

A new segment starts when the gap between consecutive observations exceeds 45 days. Segments
with fewer than 8 observations stay in the archive but are not used for model training.

| Segment | Dates | Observations |
|---|---|---|
| 0 | 2007-05-09 .. 2007-06-23 | 37 |
| 1 | 2019-01-04 .. 2019-04-30 | 94 |
| 2 | 2026-06-30 .. 2026-10-27 | 102 |

Features and targets are computed inside a segment, so a lag never jumps across a multi-year gap.

## Feature engineering (`build_features.py`)

26 features, all scale-free except the season and freshness features:

- 5 observation-lag ratios (previous five quoted prices relative to today's).
- Recent return mean and volatility over 3, 5 and 10 observations.
- Position against the 5/10-observation mean, high and low; 5-observation range.
- Momentum over 5 and 10 observations.
- Calendar season cycles (month and day-of-year sine/cosine), quarter, wheat sowing and
  harvest flags.
- Days since the previous report and last published arrivals.

## Targets (genuine only)

- `y_h7` = first verified observed price on or after `t + 7` days, within 5 extra days, inside
  the same segment.
- `y_h30` = first verified observed price on or after `t + 30` days, within 7 extra days.
- `y_h7_ratio = y_h7 / price_t` and `y_h30_ratio = y_h30 / price_t` are the training targets.

Ratio targets let the model learn "price will be about 1.03x today" instead of an absolute
number, so it works when the price level changes (about 1,000 in 2007, 4,000 in 2019,
4,800 in 2026).

## Leakage prevention

- Every feature at date `t` uses observations at or before `t` only. A unit test rebuilds the
  data with future prices multiplied by 3 and asserts that earlier features do not change.
- Training rows are dropped if their 30-day label window would reach past the training end.
- Validation and test rows are scored only with genuine later labels.
- The test period is not used for model selection, feature choice or EDA decisions.
- No future supporting-market, weather or economic values are used anywhere.

## Feature count and target counts

| Item | Value |
|---|---|
| Feature rows | 233 |
| Features | 26 |
| Rows with 7-day genuine target | 215 |
| Rows with 30-day genuine target | 160 |
| Train / validation / test observations | 182 / 12 / 15 |
