# 06. EDA Report and External Factor Analysis

EDA code: `Machine_Learning/EDA/eda.py`. Outputs:
`Machine_Learning/EDA/Statistics/eda_summary.json`, `monthly_seasonality.csv`,
`yearly_summary.csv`, `feature_correlation_target_ratio_h7.csv`,
`Machine_Learning/EDA/Visualizations/*.png`.

The held-out test observations (2026-09-09 .. 2026-09-26) are excluded from EDA decisions.

## Price statistics (train + validation, 218 genuine observations)

| Measure | Value |
|---|---|
| Mean | PKR 1,991.31 per 40 kg |
| Median | PKR 1,280 |
| Minimum | PKR 422 (2007) |
| Maximum | PKR 4,380 |
| Standard deviation | PKR 1,436.39 |
| Mean absolute change between reports | PKR 34.02 (3.09%) |
| Median gap between observations | 1 day inside blocks |

The wide spread is real: the series mixes 2007 prices (about 400-1,000) with 2019 and 2026
prices (about 3,600-4,900). This is exactly why ratio targets are used.

The exact numbers are written by the script from the real data. They are not copied by hand.

## Seasonality

- Monthly average price and box plots are saved as `monthly_mean.png` and `monthly_boxplot.png`.
- Yearly averages are saved as `yearly_mean.png`.
- Wheat sowing (Nov-Dec) and harvest (Apr-May) flags are included as features.
- The data cannot support a strong seasonal claim: only three dense blocks exist, and two of
  them cover different years. Monthly averages across such sparse years are descriptive, not
  proof of a seasonal effect.

## Stationarity and autocorrelation

- ADF test on the largest dense block (daily carry-forward, 119 days): level p-value 0.792
  (non-stationary); first-difference p-value 0.000 (stationary).
- ACF and PACF of daily changes are saved as `acf_pacf_differences.png`.
- Result: the price level is non-stationary; changes are closer to stationary. This supports
  ratio targets and change-based features, and it is one reason a continuous SARIMAX model was
  not selected.

## Correlation

Feature correlation with the 7-day ratio target is saved in
`feature_correlation_target_ratio_h7.csv` and plotted in `feature_correlation.png`.
Correlation is descriptive. It is not causation and was not used to claim any cause.

## External factors (documented, not yet collected)

Database tables exist for weather, economic indicators and crisis events. They are empty.

Variables intended for future work:
- Weather: temperature, rainfall, humidity, heatwaves, floods, droughts.
- Agricultural: production, yield, area, arrivals, harvest timing, fertilizer prices.
- Economic: inflation, USD/PKR, fuel prices, transport cost, international wheat prices.
- Government: support price, procurement, imports/exports, stock releases.
- Events: COVID-19, Russia-Ukraine war, 2022 floods, currency depreciation.

Rules that will apply when they are added:
- Store the real publication date of each value.
- Never use a future weather or economic value in an earlier forecast.
- Keep a feature only if validation performance improves or a clear explanatory value exists.
- Correlation is not causation and must not be described as a cause.

## Structural breaks and crises

The collected series contains visible level changes between blocks (for example about 4,000 in
2019 and 4,800 in 2026). No break test was run on the sparse series because tests need a
continuous series. This limitation is stated instead of guessing.
