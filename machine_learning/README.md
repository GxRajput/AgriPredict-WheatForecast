# AgriPredict Machine Learning Module - Layyah Mandi Wheat Forecast

Module owner: Noor Ul Hassan (ML and data member). University of Layyah FYP.

Wheat wholesale price forecasting for **Layyah Mandi, District Layyah, Punjab, Pakistan**.
Unit: **PKR per 40 kg**. Horizons: **next 7 days and next 30 days**.

## Current state (v1.0.0, 30 Dec 2026)

| Item | Value |
|---|---|
| Current price | PKR 6,280 per 40 kg (29 Dec 2026, AgriBazaar Pakistan Layyah page) |
| Data held | 250 quotes stored, 242 valid, 8 flagged outliers |
| Price sources | AMIS Punjab official daily list + AgriBazaar Layyah market page |
| Models compared | 23 models and baselines on the same time-ordered data |
| Best model (7-day and 30-day) | Gradient Boosting |
| 7-day forecast | 31 Dec 2026 to 6 Jan 2027, average PKR 6,309 (+0.80%) |
| 30-day forecast | 31 Dec 2026 to 29 Jan 2027, average PKR 6,399 (+3.76%), end PKR 6,516 |
| Automatic daily update | Collect, save, retrain on new price, refresh forecasts |
| Tests | 33 pytest tests pass |

Forecast dates always start from today or from the newest quote date, whichever is later.
Predictions are limited to the largest historical 7-day and 30-day price ratios, and shown
with a 95% range from past errors. The numbers are estimates, not market advice.

## Model comparison

Models were ranked on the **same time-ordered data** with a rolling time check (4 chronological
folds inside train and validation, `TimeSeriesSplit`). The test block (9 to 26 Sep 2026) was
never used for model selection.

Candidate families in `Shared/modeling.py`: Ridge, Lasso, ElasticNet, Huber, Bayesian Ridge,
SGD, K-Nearest Neighbours, Decision Tree, Random Forest, Extra Trees, Gradient Boosting,
HistGradientBoosting, AdaBoost, Bagging, Gaussian Process, Support Vector Regression (RBF and
linear), MLP, Quantile Regression and two simple baselines (last price, median ratio).
The baselines stay as benchmarks and are never selected for production.

Winner for both horizons: **Gradient Boosting**. The top 3 models per horizon and the full
table are shown in the dashboard **Model and Data** tab.

### Why not Amazon Chronos-T5-Small or XGBoost?

The proposal named Chronos-T5-Small and XGBoost as candidates. The training laptop could not
download `lightgbm`, `xgboost` or the Chronos weights (network timeouts), and the local data
is sparse (242 valid quotes over 19 years). Chronos fine-tuning on such small data would not
be reliable. The comparison was widened to 23 available models instead. This is documented
as a deviation from the proposal plan.

## Data pipeline

1. `Machine_Learning/Data_Collection/Web_Collectors/amis_collector.py` - official AMIS Punjab quotes.
2. `Machine_Learning/Data_Collection/Web_Collectors/agribazaar_collector.py` - newer Layyah quotes
   (17 to 29 Dec 2026) that AMIS has not published.
3. SQLite database: `Database/agripredict_wheat.db`.
4. `Machine_Learning/Preprocessing/preprocess.py` - chronological split and robust handling of the
   newest unlabelled quotes.
5. `Machine_Learning/Feature_Engineering/` - 26 scale-free features (lags, ratios, rolling stats,
   season flags).
6. `Machine_Learning/Training/train.py` - candidate comparison, top 3 per horizon, test evaluation,
   final refit on all labelled rows.
7. `Machine_Learning/Evaluation/` - metrics, comparison table, test predictions.
8. `Machine_Learning/Inference/predict.py` - 7-day and 30-day forecast files.
9. `Machine_Learning/Explainable_AI/explain.py` - key factors only (season, recent price level).
10. `Machine_Learning/Automation/daily_update.py` + `auto_scheduler.py` - daily collect, save,
    retrain when new data arrives, refresh forecasts.

## Dashboard and API

Start locally on Windows with `RUN_GUI.bat`, then open http://127.0.0.1:8000/.

The FastAPI service in `Prediction_Service/app.py` serves:

- `/` - dashboard with tabs: Dashboard, Forecasts, History, Model and Data.
- `/api/v1/market/latest`, `/api/v1/market/history`
- `/api/v1/forecast/7`, `/api/v1/forecast/30`, `/api/v1/forecast/summary`
- `/api/v1/models/comparison`, `/api/v1/system/status`, `/api/v1/health`

There is no API documentation page and no explanation tab.

`RUN_GUI.bat` sets `AGRIPREDICT_AUTO_UPDATE=1`. With this setting the app starts a background
daily update thread. New quotes are saved, the models learn them, and the forecasts are
refreshed. On a free cloud host the disk is reset on restart; the bundled data is shown and
forecast dates still move forward from today.

## Run the tests

```bash
.venv/Scripts/python.exe -m pytest Tests -q
```

Expected: 33 passed.

## Deploy

- Render free tier or Hugging Face Docker Space. Files: `Dockerfile`, `Deployment/render.yaml`.
- Guide: `Deployment/DEPLOYMENT_GUIDE.md`.
- Vercel is not suitable: serverless functions cannot keep SQLite writes or run daily learning.

## Folder guide

| Folder | Purpose |
|---|---|
| `Machine_Learning/Data_Collection/` | AMIS and AgriBazaar collectors |
| `Machine_Learning/Preprocessing/` | Cleaning, outliers, chronological split |
| `Machine_Learning/Feature_Engineering/` | Feature builders |
| `Machine_Learning/EDA/` | Exploratory analysis |
| `Machine_Learning/Training/` | Training and model selection |
| `Machine_Learning/Models/Production/` | Active model, config, `.joblib` files |
| `Machine_Learning/Evaluation/` | Validation and test results |
| `Machine_Learning/Inference/` | Forecast generation and latest forecasts |
| `Machine_Learning/Explainable_AI/` | Key factors for the current forecast |
| `Machine_Learning/Automation/` | Daily update and retraining |
| `Prediction_Service/` | FastAPI app and dashboard UI |
| `Tests/` | Pytest suite |
| `Deployment/` | Hosting guide and Render blueprint |
| `Documentation/` | Detailed project documentation |
