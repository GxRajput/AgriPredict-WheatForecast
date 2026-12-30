# 17. Testing Evidence

Runner: `RUN_ALL_TESTS.bat` -> `Scripts/run_all_tests.py` -> pytest.
Last run: **33 passed, 0 failed** (about 4 seconds). Evidence:
- `Reports/Testing/pytest_results.txt`
- `Reports/Testing/pytest_summary.json`
- `Logs/pytest_run.log`

## Test files and what they cover

| File | Coverage |
|---|---|
| `Tests/test_parsing.py` | AMIS HTML row parsing, malformed input, missing table, unit handling, date extraction |
| `Tests/test_database.py` | Schema init, insert, duplicate prevention, correction history, backup and restore |
| `Tests/test_features_ml.py` | Feature causality (future prices cannot change past features), genuine-target construction, target ratio, metrics, naive scale, geometric path, unsupported horizon, missing model guard, engine status |
| `Tests/test_api.py` | Health, latest, forecast endpoints, unsupported horizon, missing model and insufficient data error mapping, admin protection |
| `Tests/test_automation.py` | Forecast-to-actual reconciliation, retrain decision with no data, monitoring metrics on an empty database |
| `Tests/conftest.py` | Isolated temporary database fixtures (synthetic fixtures only for code tests; never used for real training or forecasts) |

## Manual checks performed (real, observed)

| Check | Result |
|---|---|
| `verify_environment.py` | PASS, reports written |
| Preprocessing on real data | 241 raw -> 233 valid, 8 quarantined |
| Feature build | 233 rows, 215 with 7-day target, 160 with 30-day target |
| Training | Completed in about 16 s, models saved |
| Evaluation | Reports and charts written |
| Forecast engine 7 and 30 days | JSON written, STALE_DATA warning present |
| Explanation | English and Urdu text written |
| API smoke test | `/health`, `/latest`, `/forecast/7`, `/summary`, `/explanation`, `/history`, `/model/info`, `/data/quality`, `/system/status` all 200; `/forecast/14` 400; admin without token 503 |
| Independence clean-copy test | All 11 steps PASS (`freebuff_independence_test.json`) |
| Git commit | Created, 138 files tracked |

## Not executed (honest status)

| Item | Status |
|---|---|
| Jupyter notebook execution after the feature redesign | NOT_EXECUTED |
| Google Colab notebook | NOT_EXECUTED |
| Android build / device run | NOT_EXECUTED |
| PyInstaller EXE | NOT_EXECUTED |
| Task Scheduler install | NOT_EXECUTED (user action) |
| Cloud deployment | NOT_EXECUTED (not authorised) |
| Prediction interval empirical coverage | BLOCKED (no new actuals yet) |
| Full 2007-2026 dataset tests at final size | BLOCKED (collection pending) |

## Why these are not marked PASS

A test that was not run is not a pass. These items are listed so the supervisor sees the real
state. Each has clear instructions in `NEXT_ACTIONS.md` or `START_HERE.md`.
