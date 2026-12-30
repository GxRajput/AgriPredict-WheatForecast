# Changelog

## 2026-12-30 - Web GUI and deployment files

### Added
- Web GUI served by the FastAPI service at `/`: `Prediction_Service/static/index.html`, `styles.css`, `app.js`
  (plain HTML/CSS/JS, no build step, no CDN). Tabs: Dashboard, Forecasts, History, Explanation, Model & Data.
  Shows latest verified price, 7-day and 30-day forecasts with 95% intervals, SVG price chart with
  forecast overlay, history table, English + Urdu explanation, model card, test metrics and data quality.
- `GET /` route and `/static` mount in `Prediction_Service/app.py`; `start_api.py` prints the GUI URL.
- `RUN_GUI.bat` starts the service and opens the GUI in the browser.
- Deployment: `Dockerfile`, `.dockerignore`, `Deployment/render.yaml`, `Deployment/DEPLOYMENT_GUIDE.md`
  (local run, LAN sharing, Docker, Render, Railway, Hugging Face Spaces).
- `Scripts/build_deploy_bundle.py` builds `Releases/AgriPredict_Deploy/` with GUI, API, models, database,
  processed data, Dockerfile and host configs (tested locally from the bundle: GUI 200, all API endpoints 200).
- Release packages rebuilt with the GUI and deployment files.

### Not done
- Docker image build (Docker is not installed on this laptop).
- Public cloud deployment (needs the owner's hosting account; guide and bundle are ready).

## 2026-12-30 - Release packaging and final reports

### Added
- Viva notes: `Documentation/VIVA_100_QA.md` (108 questions and answers) and `Documentation/VIVA_QUICK_REVISION.md`.
- Final reports: `FINAL_PROJECT_REPORT.md`, `FINAL_TESTING_REPORT.md`, `FINAL_COMPLETION_CHECKLIST.csv`.
- Six portable release ZIP packages in `Releases/` (Source, Runtime, Training, Documentation, Testing, Android_Integration) built by `Scripts/build_release_packages.py`.
- `Releases/SHA256SUMS.txt` (all 6 checksums verified with `sha256sum -c`) and `Releases/BACKUP_MANIFEST.txt`.
- ZIP checks: all six packages pass `testzip()`, exclude `.env`, `.venv`, `.git`, `.freebuff`, `_probe` and `Logs`, and Runtime, Source and Documentation were extracted to a temp folder to confirm the contents.

### Removed
- `_probe/` temporary development folder.

## 2026-12-29 - Version 1.0.0 (first complete release)

### Added
- Complete independent project at `G:\Machine Learning Model\AgriPredict_WheatForecast_ML`
  (the requested `E:` drive does not exist on this computer).
- Python virtual environment with tested, pinned dependencies.
- SQLite database with 22 tables, WAL mode, backup and restore.
- AMIS Punjab collector for Layyah Mandi (HTML parser, checkpoints, retries, duplicate
  prevention, resume support). 241 raw quotes collected.
- Preprocessing with documented quality rules; 8 suspect quotes quarantined.
- Observation-based feature engineering (26 features) with genuine-observation targets and
  leakage tests.
- EDA with charts and statistics; test period isolated from EDA decisions.
- Three model families (Ridge, HistGradientBoosting, ExtraTrees) plus naive and median-ratio
  baselines; SARIMAX screened out with a documented reason.
- Chronological segment-aware train/validation/test split (182/12/15 observations).
- Validation-based model selection locked before a single test evaluation.
- 7-day and 30-day forecasting engine with prediction intervals, trend, freshness warnings and
  error codes (`MODEL_NOT_AVAILABLE`, `INSUFFICIENT_VERIFIED_DATA`, `UNSUPPORTED_HORIZON`).
- Explainable AI with English and Urdu text built from actual feature contributions.
- FastAPI prediction service with 10 public endpoints (verified HTTP 200) and protected admin operations.
- Daily automatic update: collect -> preprocess -> features -> forecast -> monitor ->
  conditional retrain -> rollback.
- 11 Windows launchers, 20-option main menu.
- React Native demo (JavaScript/JSX only).
- 33 automated tests (all pass).
- 23 Mermaid diagrams.
- Full documentation, study notes, 100 viva Q&A, final reports.
- FreeBuff independence clean-copy test.
- Portable release ZIP packages with SHA-256 checksums.

### Changed from the first internal draft
- Replaced calendar carry-forward features with observation-based, scale-free features because
  official Layyah reporting is sparse and irregular.
- Training targets are price ratios, not absolute prices, so the model works across price
  levels and reporting gaps.
- Split changed to segment-aware chronological split so validation and test labels do not
  overlap and the test period really is untouched.
- Added a centred neighbourhood median outlier rule after finding AMIS quotes that jump 2-3x
  for one or two days.
- FastAPI route `/api/v1/forecast/{horizon:int}` so `/summary` and `/explanation` are not
  captured as a horizon.
- `/api/v1/market/history` now converts NaN to null (valid JSON).

### Known limitations
- AMIS server is slow and intermittently blocks repeated requests; full history collection is
  still pending.
- 30-day model accuracy is weak on the small test set.
- No weather or economic features yet.
- Task Scheduler task and cloud deployment are prepared but not installed.
