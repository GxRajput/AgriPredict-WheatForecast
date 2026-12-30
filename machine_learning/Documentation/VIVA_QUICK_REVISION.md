# Viva Quick Revision Sheet

Read this in 10 minutes before the viva. Every number here is from the project files.

## One-line project description

Predict the wheat wholesale price in Layyah Mandi (PKR per 40 kg) for 7 and 30 days, explain it in English and Urdu, serve it with FastAPI, and keep the whole pipeline runnable and independent.

## The five most important facts

1. Data is genuine AMIS Punjab (market 16, wheat 1). 241 raw quotes, 233 verified, 8 quarantined. First 2007-05-09, latest 2026-10-27.
2. Splits: train 182 / validation 12 / test 15, chronological and segment-aware.
3. Models: Ridge (7-day winner), HistGradientBoosting (30-day winner), ExtraTrees, plus naive and median-ratio baselines.
4. Test results (n=15): 7-day Ridge MAE 96.50, MAPE 2.33%. 30-day HistGB MAE 486.44, MAPE 10.05% (weak, honest).
5. Latest forecast from 4800 PKR/40 kg on 2026-10-27: 7-day avg 4887.85 (+3.22%), 30-day avg 5051.13 (+9.12%), with STALE_DATA warning.

## Numbers table

| Item | Value |
|---|---|
| Project path | `G:\Machine Learning Model\AgriPredict_WheatForecast_ML` (no E: drive) |
| Raw / verified / quarantined quotes | 241 / 233 / 8 |
| Reporting segments | 2007 (37), 2019 (94), 2026 (102) |
| Coverage since first quote | 3.28% |
| Features | 26 |
| Rows with y_h7 / y_h30 | 215 / 160 |
| Train / validation / test | 182 / 12 / 15 |
| Validation MAE, 7-day Ridge | 165.914 |
| Validation MAE, 30-day HistGB | 125.733 |
| Test 7-day Ridge | MAE 96.503, RMSE 149.203, MAPE 2.333%, WAPE 2.288% |
| Test 30-day HistGB | MAE 486.436, RMSE 504.808, MAPE 10.05%, WAPE 10.064%, R2 -129.31 |
| Path MAE (450 points) | 257.713 (day 1: 37.42, day 7: 96.50, day 30: 486.44) |
| Interval sigma | 174.49 (7d), 167.39 (30d) |
| 7-day test baseline MAE | naive 146.67, extra_trees 115.34, histgb 142.08 |
| 30-day test baseline MAE | naive 662.67, ridge 275.22, extra_trees 326.03 |
| Database | SQLite WAL, 22 tables |
| API | FastAPI, 127.0.0.1:8000, 10 public endpoints |
| Tests | 33 pytest pass, FreeBuff independence 11/11 PASS |
| Training time | about 15.6 s on CPU |
| Static check | ADF level p=0.792, difference p=0.000 |

## Split and target design (the core idea)

- Official reports are irregular. Do not invent daily prices.
- A gap over 45 days starts a new segment.
- Features and targets are built only inside a segment.
- Target is a ratio: future price / current price. Forecast price = current price x ratio.
- 7-day label: first real quote on or after t+7 (up to 5 extra days). 30-day label: on or after t+30 (up to 7 extra days).
- Feature at t uses only observations at or before t (leakage test multiplies future prices by 3 and checks no change).

## Why each choice (short answers)

- **Ratio targets:** price level rose from about 1,000 to 4,800; ratios remove the level.
- **Chronological split:** no training on the future.
- **Validation selection locked before test:** test is used once.
- **SARIMAX rejected:** irregular reporting, no reliable continuous daily series.
- **No deep learning / foundation models:** 233 rows, no GPU, large downloads, no evidence of gain.
- **Three families:** linear, boosting, randomised trees; all fast and explainable.
- **Refit on train + validation:** more data for production after selection.
- **Intervals from validation residuals:** simple and documented, approximate.
- **Direct + geometric path:** avoids recursive error compounding and missing days.

## Explainable AI

- Ridge: exact coefficient x feature value.
- Trees: permutation importance x standardised deviation (approximate).
- Latest 7-day: up = month cycle (+62.68), harvest flag (+23.4), 10-report momentum (+14.86); down = day cycle (-11.09).
- English and Urdu built from the same contributions. Not proven causes. Urdu needs a native speaker check.

## API facts

- Public: health, market/latest, market/history, forecast/7, forecast/30, summary, explanation, model/info, data/quality, system/status.
- `/forecast/14` -> 400 UNSUPPORTED_HORIZON.
- Admin needs `X-Admin-Token`; without a configured token -> 503 ADMIN_NOT_CONFIGURED.
- History converts NaN to null.

## What is NOT done (say it plainly)

- Full AMIS history (about 7,000 dates) - server slow, resumable.
- PakDataHub cross-check - needs paid key; also not independent of AMIS.
- Notebook re-run after feature redesign.
- Task Scheduler install (files ready; user decision).
- Colab run, Android build, EXE build, cloud deployment.
- Weather/economic factors not collected.

## Likely tricky questions

**Why is 30-day test weak while validation was good?**
Validation had only 12 rows and flat prices. The test period (2026-09-09..09-26) had a strong rise, so the model under-predicted (bias -486.44). Small n. More data is needed.

**Why did Ridge beat HistGB on 30-day test if HistGB won validation?**
Same reason: selection used validation only. Changing the model after seeing test would be cheating. Report both.

**Why is 7-day directional accuracy only 28.57%?**
The model predicts small rises every day, not the direction. MAE is good, direction is weak. Say this honestly.

**Why not use more features?**
Features must be computable from real reports without leakage. Weather and arrivals data were not collected. Adding weak or future-looking features would hurt.

**How do you know the pipeline is independent of FreeBuff?**
Clean-copy test: new temp folder, new venv, install from requirements, run steps, 11/11 pass, no FreeBuff references in code.

## Demo order (if asked to show the project)

1. `START_HERE.md`
2. `RUN_API.bat`, then open `http://127.0.0.1:8000/docs`
3. `/api/v1/forecast/7` and `/api/v1/explanation`
4. `Reports/Models/evaluation_report.md`
5. `Reports/Testing/freebuff_independence_test.md`
6. `Documentation/USER_ACTIONS_REQUIRED.md`
