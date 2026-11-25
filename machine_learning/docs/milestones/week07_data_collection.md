# Weeks 4-7: Historical data collection and cleaning

Proposal task 4 (ML and data member). Date: 25 Nov 2026.

## Delivered

- AMIS Punjab HTML collector with resumable date-based fetch and saved raw pages.
- Layyah wheat quote parser, unit conversion and duplicate protection.
- SQLite database with price, source, validity and quality-problem tables, plus backup.
- Cleaning rules: outlier quarantine, missing value checks, chronological split that keeps the
  newest unlabelled quote block out of the test set.
- Feature engineering: 26 scale-free features (lags, ratios, rolling statistics, season flags)
  with causality tests to block future leakage.
- EDA charts and reports: coverage by month, quality problems, price history.

## Result at this milestone

- Over 240 raw Layyah wheat quotes stored; 8 suspect quotes quarantined.
- Chronological split: train 2007-05-09 to 2026-08-24, validation 2026-08-25 to 2026-09-08,
  test 2026-09-09 to 2026-09-26.
