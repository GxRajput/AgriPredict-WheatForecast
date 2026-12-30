# 11. Database Documentation

Database: `Database/agripredict_wheat.db` (SQLite, WAL mode, foreign keys on).
Code: `Shared/db.py`. Backups: `Database/Backups/`.

## Tables

| Table | Purpose |
|---|---|
| `markets` | Market identity (Layyah id 16 seeded; other markets can be added later) |
| `commodities` | Commodity identity (wheat id 1) |
| `sources` | Data sources S01-S12 with URLs, licence, cost, access notes |
| `collection_runs` | One row per collector run (start, end, counts, status) |
| `amis_dates_checked` | Persistent checkpoint per checked AMIS date and `has_data` flag |
| `raw_quotes` | Immutable raw quotes with payload hash, unit, source, collection time |
| `daily_observations` | Verified daily prices per market/commodity/date, with status and revision |
| `monthly_observations` | Monthly mean/median/min/max/count from verified observations |
| `weather_observations` | Empty; prepared for future weather features |
| `economic_indicators` | Empty; prepared for future macro features |
| `crisis_events` | Empty; prepared for event flags with source and availability date |
| `historical_corrections` | Audit log of corrections (old value, new value, reason, time) |
| `data_quality_problems` | Every quality problem found by preprocessing |
| `training_experiments` | Each training run: config, metrics, duration, status |
| `model_versions` | Model artifacts with horizon, path, metrics, production flag |
| `forecast_runs` | One row per generated forecast (horizon, model, source actual date) |
| `forecast_values` | Individual predicted values with lower/upper intervals |
| `actual_vs_predicted` | Forecast values matched to genuine later observations |
| `retraining_history` | Retrain triggers, champion/challenger results, promotion decision |
| `automation_history` | Daily automation runs and their steps |

## Integrity rules

- Unique index on (`market_id`, `commodity_id`, `obs_date`) in `daily_observations` prevents
  duplicate ingestion. Raw quotes have a unique payload hash.
- All writes use parameterised SQL (`?`), never string formatting.
- Writes happen inside transactions; the collector commits after small batches.
- Backups use SQLite's backup API (`db.backup_database()`), not a file copy.
- Restore validates the backup before replacing the live database.
- The database is excluded from Git (see `.gitignore`) and is preserved by backup manifests.

## Common queries

Latest verified price:

```sql
SELECT obs_date, price_40kg FROM daily_observations
WHERE market_id=16 AND commodity_id=1 AND verification_status NOT LIKE 'flagged%'
ORDER BY obs_date DESC LIMIT 1;
```

Count by status:

```sql
SELECT verification_status, COUNT(*) FROM daily_observations GROUP BY 1;
```

Latest forecast:

```sql
SELECT fr.run_at, fr.horizon, fv.target_date, fv.predicted_price
FROM forecast_runs fr JOIN forecast_values fv ON fv.run_id = fr.id
ORDER BY fr.id DESC, fv.lead_day LIMIT 30;
```

## Backup and restore

```
.venv\Scripts\python.exe -c "from Shared import db; db.backup_database()"
```

Restore: `db.restore_database(backup_path)` after validating. See doc 16.
