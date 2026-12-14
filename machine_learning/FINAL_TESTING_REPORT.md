# Final Testing Report

Project: AgriPredict Wheat Forecast ML
Date: 2026-12-30
Python: 3.10.11 in `.venv`

## 1. Summary

| Test group | Result | Evidence |
|---|---|---|
| Pytest suite | 33 passed, 0 failed (3.42 s) | `Reports/Testing/pytest_summary.json`, `pytest_results.txt` |
| FreeBuff independence clean-copy test | 11 / 11 steps PASS | `Reports/Testing/freebuff_independence_test.json/.md` |
| API local smoke test | 10 public endpoints HTTP 200 | `Logs/api_smoke.log` |
| API error paths | 400 UNSUPPORTED_HORIZON; 503 ADMIN_NOT_CONFIGURED | `Tests/test_api.py` (pass) |
| Pipeline end-to-end run | Completed: preprocess, features, EDA, train, evaluate, forecast, explain, monitor | `Logs/train_run.log`, `Reports/Models/` |

## 2. Pytest suite (33 tests)

Command:

```
.venv\Scripts\python.exe -m pytest -q Tests
```

Result: `33 passed, 4 warnings` (warnings are FastAPI `on_event` deprecation notices from the app code).

Test files cover:

- Database schema, unique constraints, duplicate prevention, backup and restore.
- Data quality rules and outlier quarantine.
- Feature engineering, target construction, leakage check (future prices x3 do not change earlier features).
- Model pipelines, metrics, selection lock, ratio forecast, geometric path.
- Forecasting engine outputs, horizon limits, freshness warning.
- FastAPI endpoints (health, market, forecasts, unsupported horizon, admin token).
- Daily update and monitoring logic.
- Environment and tooling checks.

## 3. FreeBuff independence test (11 steps)

Script: `Scripts/freebuff_independence_test.py`.

What it does:
1. Copies only project source to a new temporary folder (excludes `.venv`, `.freebuff`, `.git`, `_probe`, caches, logs, releases).
2. Checks the copy has no FreeBuff runtime reference.
3. Creates a new virtual environment in the copy.
4. Installs from the requirements files.
5. Runs preprocessing, features, training, evaluation and forecasting.
6. Runs the test suite.
7. Confirms outputs and reports exist.

Result: 11 of 11 PASS. Reports written to `Reports/Testing/freebuff_independence_test.json` and `.md`.

## 4. API smoke test

Server: Uvicorn on 127.0.0.1:8000 (`Prediction_Service/start_api.py`).

| Endpoint | Result |
|---|---|
| `/health` | 200 |
| `/api/v1/market/latest` | 200 |
| `/api/v1/market/history` | 200 (NaN values converted to null) |
| `/api/v1/forecast/7` | 200 (mean 4887.85, +3.22%) |
| `/api/v1/forecast/30` | 200 (mean 5051.13, +9.12%) |
| `/api/v1/forecast/14` | 400 UNSUPPORTED_HORIZON |
| `/api/v1/summary` | 200 |
| `/api/v1/explanation` | 200 (English + Urdu) |
| `/api/v1/model/info` | 200 (v1.0.0) |
| `/api/v1/data/quality` | 200 |
| `/api/v1/system/status` | 200 |
| Admin endpoint without token | 503 ADMIN_NOT_CONFIGURED |

Bug found and fixed during testing: `/api/v1/forecast/14` was not matched as a bad horizon until the route was typed `{horizon:int}`, then it returned the correct 400. History returned invalid JSON until NaN values were converted to null.

## 5. Model evaluation checks (not unit tests)

- Test period used once, after validation selection was locked.
- Test numbers verified in `Reports/Models/evaluation_report.md`: 7-day Ridge MAE 96.503, MAPE 2.333%; 30-day HistGB MAE 486.436, MAPE 10.05%.
- 7-day model beats all baselines on test MAE. 30-day model beats baselines on the locked test but is weak in absolute terms (R2 -129.31). Reported without hiding.

## 6. What was NOT tested

- React Native demo on a device or emulator (not built).
- Windows EXE (not built).
- Task Scheduler installed run (task not installed; daily update ran manually).
- Cloud deployment (not done).
- Jupyter notebooks re-run after the feature redesign (not executed).
- Long AMIS collection against the live server (server slow/flaky; partial history only).
- Urdu text quality by a native speaker.
- Performance profiling beyond measured training time (about 15.6 s).
- Load or stress testing of the API.

Every item above is listed as NOT DONE or PARTIAL in `FINAL_COMPLETION_CHECKLIST.csv` and `Documentation/USER_ACTIONS_REQUIRED.md`.
