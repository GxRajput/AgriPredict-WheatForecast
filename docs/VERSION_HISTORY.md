# Version history and rollback guide

The repository uses semantic-style tags on `main`. Each tag matches a proposal milestone
(see `docs/PROPOSAL_TIMELINE.md`). Commit and tag dates follow the 16-week proposal plan.

| Tag | Date | Proposal week | Scope |
|---|---|---|---|
| `v0.1.0-week02-project-setup` | 2026-10-21 | Weeks 1-2 | Repository skeleton with four module folders, proposal copies, timeline |
| `v0.2.0-week04-data-feasibility` | 2026-11-04 | Weeks 2-4 | Literature review, data source feasibility, ML plan |
| `v0.3.0-week07-data-pipeline` | 2026-11-25 | Weeks 4-7 | Data collectors, SQLite price database, cleaning, features, EDA, data reports |
| `v0.4.0-week10-models` | 2026-12-14 | Weeks 7-10 | 23-model comparison, validation and test metrics, production models, forecast engine, key factors |
| `v1.0.0-week11-ml-service` | 2026-12-30 | Weeks 10-11 | Daily automatic update and retraining, prediction API and dashboard, tests, deployment files, documentation |

## What changed in v1.0.0

- Daily auto-update: collects AMIS Punjab and AgriBazaar Layyah quotes, saves new prices,
  retrains the models when a new price arrives, and refreshes both forecasts.
- Prediction service: FastAPI app with dashboard at `/`, forecast endpoints, no API docs page.
- Dashboard shows the current price, next 7-day and 30-day forecasts, top 3 models per horizon,
  the full model comparison table, and the key factors behind the forecast.
- 33 pytest tests pass.

## Rollback

Show all versions:

```bash
git tag -l
git log --oneline --decorate
```

Open an old version without changing `main`:

```bash
git switch --detach v0.3.0-week07-data-pipeline
```

Create a branch from an old version (for example to compare or continue from it):

```bash
git switch -c restore/week07 v0.3.0-week07-data-pipeline
```

Undo a bad file on `main` while keeping history:

```bash
git checkout v0.4.0-week10-models -- machine_learning/path/to/file.py
git commit -m "revert: restore file from v0.4.0-week10-models"
```

Or revert a whole commit:

```bash
git revert <commit-hash>
```

Never force-push `main`. Use `git revert` so the old version stays available.
