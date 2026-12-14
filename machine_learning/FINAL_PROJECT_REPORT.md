# Final Project Report: AgriPredict Wheat Forecast ML

Version: 1.0.0 (release)
Date: 2026-12-30
Project path: `G:\Machine Learning Model\AgriPredict_WheatForecast_ML`
Note: the requested path was `E:\AgriPredict_WheatForecast_ML`. This PC has no E: drive, so the project is on G:.

## 1. Goal

Forecast the wheat wholesale price in Layyah Mandi, Punjab, Pakistan, in PKR per 40 kg, for 7 days and 30 days ahead. Use genuine price data only. Explain the forecast in English and Urdu. Serve it through an API and a React Native demo. Keep the project independent of FreeBuff at runtime.

## 2. What was built

| Part | Where | Status |
|---|---|---|
| Data collection (AMIS Punjab) | `Machine_Learning/Data_Collection/` | DONE, history PARTIAL (server slow) |
| SQLite database (22 tables) | `Database/agripredict_wheat.db`, `Shared/db.py` | DONE |
| Preprocessing and quality rules | `Machine_Learning/Preprocessing/preprocess.py` | DONE |
| Feature engineering (26 features) | `Machine_Learning/Feature_Engineering/build_features.py` | DONE |
| EDA and charts | `Machine_Learning/EDA/` | DONE |
| Training (3 families + 2 baselines) | `Machine_Learning/Training/train.py` | DONE |
| Evaluation (validation + untouched test) | `Machine_Learning/Evaluation/evaluate.py` | DONE |
| Forecasting engine | `Machine_Learning/Inference/predict.py` | DONE |
| Explainable AI (English + Urdu) | `Machine_Learning/Explainable_AI/explain.py` | DONE |
| Monitoring and conditional retraining | `Machine_Learning/Monitoring/` | DONE (code + manual run) |
| FastAPI service | `Prediction_Service/app.py` | DONE, verified locally |
| React Native demo (JavaScript + JSX) | `Android_Integration/` | Source only, NOT built |
| Windows launchers (11 `.bat`) and menu | project root, `main.py` | DONE |
| Daily update and Task Scheduler files | `Deployment/` | Code DONE, task NOT installed |
| Automated tests | `Tests/` | 33 passed |
| FreeBuff independence test | `Scripts/freebuff_independence_test.py` | 11/11 PASS |
| Documentation and viva notes | `Documentation/`, root docs | DONE |
| Release packages | `Releases/` | DONE |

## 3. Data (genuine only)

- Source: AMIS Punjab official daily wholesale price page (HTTP, market id 16, commodity id 1 for wheat).
- Unit: AMIS PKR per 100 kg x 0.4 = PKR per 40 kg.
- Raw quotes: 241. Verified observations: 233. Quarantined outliers: 8.
- First verified quote: 2007-05-09. Latest verified quote: 2026-10-27 at 4800 PKR per 40 kg.
- Coverage: 3.28% of calendar days since the first quote. AMIS does not report Layyah wheat every day.
- Dense reporting segments: 2007-05-09..2007-06-23 (37), 2019-01-04..2019-04-30 (94), 2026-06-30..2026-10-27 (102). A gap over 45 days starts a new segment.
- Quarantine example: 2026-06-29/30 at 8500 and 2026-11-12 at 16400 against neighbours near 4500-4900.
- No price was invented, interpolated into fake days, or taken from another mandi.

## 4. Method

- Features: 26 observation-based, mostly scale-free features (lag ratios, recent return mean and volatility, position against recent mean/high/low, range, momentum, calendar cycles, sowing/harvest flags, days since last report, last arrivals).
- Targets: genuine future price / current price (`y_h7_ratio`, `y_h30_ratio`). A forecast price is current price x predicted ratio.
- Splits (chronological, segment-aware): train 182 (2007-05-09..2026-08-24), validation 12 (2026-08-25..2026-09-08), test 15 (2026-09-09..2026-09-26). Later rows are used only for live forecasting.
- Models: Model_01 Ridge, Model_02 HistGradientBoosting, Model_03 ExtraTrees. Baselines: naive last price and median ratio.
- Tuning: Ridge alpha {0.1, 1, 10, 100}; HistGB 3 grids; ExtraTrees 2 grids. Seed 42.
- Selection: lowest validation MAE per horizon, locked before test. Production model refitted on train + validation.
- Rejected: SARIMAX, ETS (irregular reporting), deep learning and foundation models (233 rows, no GPU, large downloads, no evidence of gain).
- Explainable AI: exact Ridge contributions; approximate tree contributions (permutation importance x standardised deviation); English and Urdu text. Stated as contributions, not proven causes.

## 5. Results (real numbers)

Validation MAE (n=12): 7-day Ridge 165.914; 30-day HistGB 125.733.

Untouched test (n=15):

| Horizon | Model | MAE | RMSE | MAPE | WAPE | Directional accuracy | Bias |
|---|---|---|---|---|---|---|---|
| 7-day | Ridge | 96.503 | 149.203 | 2.333% | 2.288% | 28.57% | +54.134 |
| 30-day | HistGB | 486.436 | 504.808 | 10.05% | 10.064% | 14.29% | -486.436 |

Test baseline comparison (MAE): 7-day naive 146.667, median ratio 146.667, HistGB 142.079, ExtraTrees 115.339, Ridge 96.503 (winner). 30-day naive 662.667, median ratio 694.749, Ridge 275.219, ExtraTrees 326.032, HistGB 486.436 (validator winner, test weaker).

Path evaluation (15 test origins, 450 points): path MAE 257.713; day 1: 37.42; day 7: 96.50; day 30: 486.44.

Interpretation: the 7-day model is useful (about 2.3% average error). The 30-day model is weak (about 10% error, negative R2 -129.31, under-predicts a rising market). It beat the baselines on the locked test, but Ridge and ExtraTrees did better on test despite losing on validation. The project keeps the validation choice and reports the gap. More genuine data is the first fix.

Latest forecast (from 2026-10-27 at 4800 PKR/40 kg):

- 7-day: min 4821.76, max 4954.43, mean 4887.85, increasing, +3.22%.
- 30-day: min 4821.76, max 5237.52, mean 5051.13, increasing, +9.12%.
- 95% interval sigma from validation residuals: 174.49 (7-day), 167.39 (30-day).
- Warning: STALE_DATA (latest quote 47 days old at forecast time). The forecast reflects that old price.

## 6. Service, app and automation

- FastAPI on 127.0.0.1:8000. 10 public endpoints verified HTTP 200: `/health`, `/api/v1/market/latest`, `/history`, `/forecast/7`, `/forecast/30`, `/summary`, `/explanation`, `/model/info`, `/data/quality`, `/system/status`.
- `/api/v1/forecast/14` returns 400 UNSUPPORTED_HORIZON.
- Admin endpoints return 503 ADMIN_NOT_CONFIGURED when no token is set; token check is tested.
- React Native demo in JavaScript and JSX only (no TypeScript): `App.jsx`, components and service layer. Not built or run on a device.
- Daily update: `daily_update.py` ran manually on 2026-12-29. Task Scheduler XML and silent `.bat` are ready but not installed.
- Monitoring and conditional retraining with rollback exist in code and tests. No live trigger has fired because no new data arrived.

## 7. Testing and independence

- Pytest: 33 passed, 0 failed (`Reports/Testing/pytest_summary.json`).
- FreeBuff independence clean-copy test: copied source to a temp folder, fresh virtual environment, all 11 steps PASS (`Reports/Testing/freebuff_independence_test.json/.md`).
- API smoke test log: `Logs/api_smoke.log`.

## 8. Not done (honest list)

- Full AMIS 2007-2026 history (about 7,000 dates) not collected. Server slow/blocks; collector is resumable.
- PakDataHub cross-check not done (no key; not independent of AMIS).
- Notebooks were written before the feature redesign and were not re-run. Colab notebook not run.
- Task Scheduler task not installed. Cloud deployment not done. EXE not built. Android app not built/run.
- Weather, economic and crisis data not collected; schema and documentation only.
- Urdu explanation text was not reviewed by a native speaker.

Details and steps for each are in `Documentation/USER_ACTIONS_REQUIRED.md`.

## 9. Where to look

- Start: `START_HERE.md`, `README.md`
- Progress and state: `PROJECT_PROGRESS.md`, `NEXT_ACTIONS.md`, `Reports/Development/project_state.json`
- Metrics: `Reports/Models/evaluation_report.md`, `Reports/Models/test_metrics.json`
- Explanations: `Reports/Models/explanation_latest.md/.json`
- Diagrams: `Reports/Diagrams/architecture.md` (23 Mermaid diagrams)
- Viva: `Documentation/VIVA_100_QA.md`, `Documentation/VIVA_QUICK_REVISION.md`
- Study: `Documentation/STUDY_NOTES.md`
- Testing: `FINAL_TESTING_REPORT.md`, `Reports/Testing/`
- Checklist: `FINAL_COMPLETION_CHECKLIST.csv`
