# Project Progress

Updated: 2026-12-30

Status legend: DONE, PARTIAL, BLOCKED (external), NOT DONE.

| Phase | Status | Evidence |
|---|---|---|
| STEP 01 Environment verification | DONE | `Reports/Environment/system_verification.json/.md` |
| STEP 02 Project structure | DONE | full folder tree under project root |
| STEP 03 Virtual environment | DONE | `.venv` Python 3.10.11, import check passed |
| STEP 04 Dependencies | DONE | `requirements*.txt`, `requirements-lock.txt` |
| STEP 05 Jupyter kernel + notebook | DONE (kernel + notebook created; 00 notebook executed check pending) | kernel `agripredict_wheat` |
| STEP 06 Git checkpoints | DONE | local repo, first commit 407ba6b |
| STEP 07 Source research | DONE | 12 sources in `Reports/Data/source_registry.json`, `source_discovery_report.md` |
| STEP 08 Historical collection | PARTIAL | 241 raw quotes; AMIS server slow, full history still running is required |
| STEP 09 Database | DONE | 22 tables, WAL, backup/restore, tests pass |
| STEP 10 Dataset structure / authentication | DONE | data dictionary, unit conversion, quality flags |
| STEP 11 Coverage and quality | DONE | `Reports/Data/coverage_*`, `quality_problems.csv` |
| STEP 12 Preprocessing and outliers | DONE | 8 quarantined quotes, documented rules |
| STEP 13 External factors | PARTIAL | schema and documentation only; no weather/economic data collected |
| STEP 14 EDA | DONE | `Machine_Learning/EDA/`, validation/test isolation |
| STEP 15 Feature engineering | DONE | 26 features, leakage tests pass |
| STEP 16 Model research | DONE | candidates screened; SARIMAX rejected with reason |
| STEP 17 Top three model families | DONE | Ridge, HistGB, ExtraTrees + 2 baselines |
| STEP 18 Splits | DONE | 182 / 12 / 15 chronological segment-aware |
| STEP 19 Training | DONE | `Logs/train_run.log`, artifacts in `Models/Production` |
| STEP 20 Evaluation | DONE | test metrics, comparison, path, plots |
| STEP 21 Final selection | DONE | active model v1.0.0, selection locked before test |
| STEP 22 Forecasting engine | DONE | `forecast_7day_latest.json`, `forecast_30day_latest.json` |
| STEP 23 Explainable AI (EN + UR) | DONE | `Reports/Models/explanation_latest.*` |
| STEP 24 Automatic daily collection | DONE (code + manual run); scheduler install pending (user) | `daily_update.py`, `RUN_DAILY_UPDATE.bat` |
| STEP 25 Continuous learning | DONE (code); live trigger needs new data | monitor + conditional retrain + rollback |
| STEP 26 FastAPI service | DONE | 10 public endpoints tested 200, 400 for unsupported horizon; web GUI at `/` |
| Web GUI | DONE | `Prediction_Service/static/` (HTML/CSS/JS), served at `/`; all tabs checked in browser |
| STEP 27 React Native demo (JS/JSX) | DONE (source + docs); not run on a device | `Android_Integration/` |
| STEP 28 Windows launchers + optional EXE | DONE (launchers); EXE evaluated, not built | 11 `.bat` files |
| STEP 29 Automation and deployment | PARTIAL | Task Scheduler files ready, not installed; web GUI + `Dockerfile` + deploy bundle ready; public cloud publishing needs owner account |
| STEP 30 Testing | DONE | 33 pytest tests pass, evidence in `Reports/Testing/` |
| Security review | DONE | `Documentation/16_backup_restore_security.md` |
| Documentation | DONE | `Documentation/`, README, START_HERE, final reports |
| Study notes and 100 viva Q&A | DONE | `Documentation/STUDY_NOTES.md`, `VIVA_100_QA.md` (108 Q&A), `VIVA_QUICK_REVISION.md` |
| Diagrams | DONE | 23 Mermaid diagrams |
| FreeBuff independence test | DONE | `Reports/Testing/freebuff_independence_test.json/.md` |
| Release packages | DONE | `Releases/` 6 ZIP packages rebuilt with GUI, `SHA256SUMS.txt` verified, `BACKUP_MANIFEST.txt`; `Releases/AgriPredict_Deploy/` ready to deploy |
| Final reports | DONE | root `FINAL_*` files |

## Data counts

| Metric | Value |
|---|---|
| Raw quotes | 241 |
| Verified observations | 233 |
| Quarantined | 8 |
| Earliest verified | 2007-05-09 |
| Latest verified | 2026-10-27 |
| Dense blocks | 3 |
| Feature rows | 233 |
| Rows with 7-day target | 215 |
| Rows with 30-day target | 160 |

## Model results (real, no fabrication)

Validation (n=12): 7-day Ridge MAE 165.91; 30-day HistGB MAE 125.73.

Test (n=15): 7-day Ridge MAE 96.50, MAPE 2.33%, RMSE 149.20.
30-day HistGB MAE 486.44, MAPE 10.05%, RMSE 504.81, bias -486.44.

## Not done (honest list)

- Full 2007-2026 AMIS history download (about 7,000 dates) - slow server, still pending.
- PakDataHub cross-check - needs API key.
- Jupyter notebook execution has not been re-run after the feature redesign.
- React Native app not built or run on an Android device.
- Windows EXE not built.
- Docker image not built (Docker is not installed on this laptop); public cloud deployment not published (needs owner hosting account, see `Deployment/DEPLOYMENT_GUIDE.md`).
- Task Scheduler task not installed (needs the user's approval).
- Cloud hosting not deployed.
- Weather/economic/crisis features are not collected yet.
