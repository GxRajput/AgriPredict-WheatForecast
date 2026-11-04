# Weeks 2-4: Literature review and data source feasibility

Proposal task 2 (all members; ML part by ML and data member). Date: 4 Nov 2026.

## Literature and method review

- Crop price forecasting with machine learning uses lagged prices, price ratios, rolling
  averages and seasonal indicators. Random train/test splits leak future information, so
  time-ordered splits are required.
- Proposal references: Chronos time-series foundation models, Google Places for buyer search,
  WMO weather guidance, and a crop yield prediction review.
- Selection rule fixed before any test run: pick the best model on validation and rolling
  time-check error; evaluate once on the last chronological block; report all errors honestly.

## Data source feasibility for Layyah wheat

| Source | Type | Coverage found | Decision |
|---|---|---|---|
| AMIS Punjab daily wholesale list | Official government market report | Layyah wheat quotes from 2007 to 12 Nov 2026, sparse blocks | Primary source |
| AgriBazaar Pakistan Layyah page | Private market page | Wheat quotes 17 to 29 Dec 2026 | Secondary source for new quotes |
| PakDataHub | Paid API | Needs an API key | Skipped (cost) |
| Weather and economic series | External | Not aligned with quote dates | Deferred to Task 7 |

## Feasibility findings

- Layyah wheat reporting is dense only in three blocks: 2007, 2019 and 2026. Daily continuous
  modelling has gaps, so observation-based features are used.
- Unit is PKR per 100 kg on AMIS; converted to PKR per 40 kg (`price x 0.4`) to match the local
  market unit and the app display.
- Target is the price ratio after 7 days and after 30 days, which keeps the model scale free.
- Data quality rule: quotes with extreme jump ratios are quarantined and excluded from training.
