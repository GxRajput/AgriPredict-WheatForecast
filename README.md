# AgriPredict - Crop Price Forecasting and Farm ERP

Final Year Project (FYP), Faculty of Computing and Engineering, University of Layyah.

- **Supervisor:** Engr. Dr. M. Faheem Khalil Paracha
- **Team (Group 1):** Noor Ul Hassan (Group Leader), Muhammad Shoaib, Mansha Sarfraz, Muhammad Araiz
- **Proposal submitted:** 19-10-2026
- **Repository:** `AgriPredict-WheatForecast`

This repository is split into the four project modules. Work in this repository is done on the
**machine learning module only**. The other three folders are placeholders for the module owners.

| Folder | Module | Owner | Status |
|---|---|---|---|
| `machine_learning/` | Wheat price forecasting (data, models, API, dashboard) | ML and data member (Noor Ul Hassan) | Active - v1.0.0 |
| `frontend/` | Android app (React Native, JavaScript, JSX) | Frontend member | Placeholder only |
| `backend/` | Application backend service | Backend member | Placeholder only |
| `database/` | Farm ERP database schema and records | Database member | Placeholder only |

## Machine learning module (v1.0.0)

- Market: **Layyah Mandi, District Layyah, Punjab, Pakistan**. Crop: **wheat**. Unit: **PKR per 40 kg**.
- **Current price:** PKR 6,280 per 40 kg (29 Dec 2026, AgriBazaar Layyah market page).
- **Models tested:** 23 models and baselines compared on the same time-ordered data.
- **Best model:** Gradient Boosting for both the 7-day and 30-day horizon.
- **Forecast:** next 7 days (31 Dec 2026 to 6 Jan 2027) and next 30 days (to 29 Jan 2027).
- **Daily learning:** the app fetches new Layyah wheat quotes every day, saves them in the database,
  retrains the models when a new quote arrives, and refreshes the forecasts.
- **Start locally (Windows):** run `machine_learning/RUN_GUI.bat` and open http://127.0.0.1:8000/.

See `machine_learning/README.md` for details, `docs/PROPOSAL_TIMELINE.md` for the proposal schedule,
and `docs/VERSION_HISTORY.md` for tags and rollback steps.

## Versioning and rollback

Every proposal milestone is a separate commit and an annotated tag on `main`
(`v0.1.0` to `v1.0.0`). To inspect or restore an earlier version:

```bash
git tag -l
git switch -c restore/<tag> <tag>
```

Do not rewrite `main` history. To undo a bad change, revert it with a new commit:

```bash
git revert <commit>
```

## Deploy with GitHub

The machine learning module runs as a Python FastAPI service with a SQLite database.
It ships a `Dockerfile` and a `render.yaml` blueprint inside `machine_learning/`.

1. Push this repository to GitHub.
2. Create a free Render account, choose **New > Blueprint**, and select this repository.
   Set the Blueprint path to `machine_learning/render.yaml`.
3. Render builds and starts the dashboard. Hugging Face Docker Spaces also work:
   upload the `machine_learning/` folder contents to a Docker Space.
4. Full steps: `machine_learning/Deployment/DEPLOYMENT_GUIDE.md`.
