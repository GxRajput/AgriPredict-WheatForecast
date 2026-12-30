# 15. Automatic Daily Update, Retraining and Deployment

## Daily update (`Machine_Learning/Automation/daily_update.py`)

Run manually: `RUN_DAILY_UPDATE.bat` (or menu option 16).
Steps, each logged in `Logs/daily_update.log` and `automation_history`:

1. Collect the latest AMIS Layyah wheat quote(s) using the existing checked-date checkpoint.
2. Preprocess: quality checks, quarantine, coverage, splits.
3. Rebuild features and targets.
4. Generate 7-day and 30-day forecasts; save them to `forecast_runs` and `forecast_values`.
5. Monitor: match saved forecasts with newly arrived genuine observations, compute error metrics,
   drift indicators and a retrain decision.
6. If justified (30+ new observations, 90+ days since training, or error > 1.5x validation MAE),
   retrain; promote the new model only if validation improves; otherwise keep the champion.
7. Generate a fresh explanation and write the run summary.

Rules honoured:
- A new observation is appended, never overwritten.
- Missing observations are never replaced with fake prices.
- If no new quote exists, the last verified price is returned with its original date and a
  freshness warning.
- The production model is not replaced by a worse challenger.
- Heavy retraining does not run every day; it is conditional.

## Continuous learning and rollback

- Champion/challenger: the active model is the champion. A retrain produces a challenger; it is
  promoted only when its validation MAE is better.
- Old production artifacts are archived under `Machine_Learning/Models/Archived/` with a tag.
- `POST /api/v1/admin/rollback` restores the previous production configuration.
- `retraining_history` records the trigger, metrics and decision.

## Monitoring (`monitor.py`)

Outputs `Reports/Models/monitoring_latest.json`:
- matched forecast values vs genuine actuals,
- MAE / MAPE / bias per horizon,
- days since the latest observation,
- price-level drift z-score,
- retrain decision with reasons,
- count of quality problems.

## Scheduled execution on Windows

Files are ready in `Deployment/`:
- `AgriPredict_Daily_Update.xml` - Task Scheduler task definition (daily at 18:30 PKT)
- `TASK_SCHEDULER_SETUP.md` - step-by-step install and verification
- `run_daily_update_silent.bat` - wrapper with log redirection

The task was **not installed** during development because installing a system scheduled task
needs the owner's approval. It is a per-user task and uses no administrator rights.

## Local vs cloud

- Local automation works while this laptop is on and the user is logged in.
- If the laptop is switched off, nothing runs. There is no cloud deployment.
- Cloud hosting was evaluated only on paper (free tiers sleep, storage is ephemeral, and model
  retraining needs CPU time). No cloud service was purchased or deployed.
- Any future deployment must keep the same rules: genuine data only, no public exposure without
  authentication, and no claim of "deployed" until it is actually verified.

## Environment variables

| Name | Purpose | Default |
|---|---|---|
| `AGRIPREDICT_API_HOST` | API bind address | `127.0.0.1` |
| `AGRIPREDICT_API_PORT` | API port | `8000` |
| `AGRIPREDICT_ADMIN_TOKEN` | Admin endpoints token | empty (admin disabled) |
| `PAKDATAHUB_API_KEY` | Optional PakDataHub importer | empty (importer refuses) |
