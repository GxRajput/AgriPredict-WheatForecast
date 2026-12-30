# Project Context - AgriPredict Wheat Forecast ML

Last updated: 2026-12-29 (Pakistan Standard Time)

## What this project is

An independent Machine Learning module that forecasts wheat wholesale prices for one market
only: Layyah Mandi, District Layyah, Punjab, Pakistan. It is built for a BS Computer Science
academic project and for later integration into the AgriPredict Final Year Project Android app.

Approved technology direction: Python for all ML and service work; JavaScript + JSX for the
React Native demonstration; SQLite for storage; Git for version control; Jupyter notebooks for
experiments; FastAPI for the local prediction service.

## Hard rules followed

- Only wheat, only Layyah Mandi, only 7-day and 30-day horizons.
- Prices are genuine official AMIS Punjab quotes. Missing prices are never invented.
- The modelling target is always a verified Layyah wheat quote (modal/FQP price), converted
  from PKR per 100 kg to PKR per 40 kg with `x 0.4`.
- No other market's price is used as the Layyah target.
- FreeBuff is not a runtime dependency. Nothing in the code imports `.freebuff`.
- No paid services, no purchases, no external publishing, no destructive git commands.

## Actual environment (verified)

- Windows 10 Pro 19045, 64-bit
- Intel Core i5-4570S, 4 cores / 4 logical processors
- RAM about 16.6 GB
- Python 3.10.11 64-bit in `.venv`
- Git 2.56.0, VS Code 1.151.1, Pakistan Standard Time (UTC+5)
- AMIS Punjab is reachable only over plain HTTP (`http://amis.pk`); HTTPS fails on this network.

## Data source decision

Primary source: AMIS Punjab official daily wholesale price list
`http://www.amis.pk/ViewPrices.aspx?searchType=1&commodityId=16`
(market Layyah id 16, commodity wheat id 1, FQP/modal price in PKR per 100 kg).

The AMIS online archive for Layyah starts on 2007-05-09. The older 1991-2007 AMIS report covers
only five major cities and does not include Layyah. PakDataHub has the same AMIS data behind an
API key (free tier 500 calls/month, one year of history; full history is paid). It was not
purchased. MandiOye, AgriBazaar, Kissan Market and similar sites republish the same AMIS data
and were not used as independent sources.

## Current dataset state

- Database: `Database/agripredict_wheat.db` (SQLite, WAL mode).
- Raw AMIS quotes: 241. Verified observations: 233. Quarantined: 8.
- Verified range: 2007-05-09 .. 2026-10-27.
- Dense reporting blocks: 2007 (37 obs), 2019 (94 obs), 2026 (102 obs).
- Latest verified price: 2026-10-27, PKR 4,800 per 40 kg.
- 2026-11-12 quote of PKR 16,400 per 40 kg is quarantined as a suspect AMIS entry
  (local neighbourhood ratio 3.4x) and is not used anywhere.

## Modelling decision

Official Layyah reporting is sparse and irregular. Features are therefore observation-based and
scale-free (lag ratios, rolling return statistics, momentum, range, freshness) plus calendar
season flags. Training targets are price ratios (future genuine price / current price), so
patterns transfer across price levels and reporting gaps. Reporting segments are split when the
gap between observations is more than 45 days; segments shorter than 8 observations are kept in
the archive but not used for modelling.

Splits are chronological and segment-aware:
- Train: 2007-05-09 .. 2026-08-24 (182 observations)
- Validation: 2026-08-25 .. 2026-09-08 (12 observations)
- Test (untouched): 2026-09-09 .. 2026-09-26 (15 observations)
- Latest unlabelled observations (after 2026-09-27) are used only by the live forecast engine.

## Model families

- Model_01: Ridge Regression (linear family)
- Model_02: HistGradientBoostingRegressor (gradient boosting family)
- Model_03: ExtraTreesRegressor (tree ensemble family)
- Baselines: naive last price; median historical ratio
- SARIMAX: screened out (insufficient continuous daily history for stable estimation)

Validation-selected winners: 7-day Ridge (MAE 165.91), 30-day HistGradientBoosting (MAE 125.73).

## Current status

All main phases are complete and verified: environment, project structure, venv, dependencies,
database, collection, preprocessing, features, EDA, training, evaluation, forecasts,
explanations, FastAPI service, automation, monitoring, tests, documentation, independence test.

Remaining work is external: finish the long AMIS history collection, install the scheduled task,
optionally run the Colab notebook, and optionally purchase a PakDataHub key for cross-checking.
