# 02. Project Folder and File Explanation

```
AgriPredict_WheatForecast_ML/
  main.py                     20-option menu
  START_PROJECT.bat           opens main.py with the venv interpreter
  SETUP.bat                   creates .venv and installs requirements
  CHECK_ENVIRONMENT.bat       env verification
  RUN_DATA_COLLECTION.bat     latest prices (collector)
  RUN_DATA_VALIDATION.bat     validate_dataset.py
  RUN_TRAINING.bat            preprocess -> features -> train
  RUN_EVALUATION.bat          evaluate.py
  RUN_PREDICTION.bat          predict.py --horizon 7 (and 30)
  RUN_API.bat                 start FastAPI
  RUN_DAILY_UPDATE.bat        daily_update.py
  RUN_ALL_TESTS.bat           pytest
  .env.example                environment variables (admin token, API port)
  .gitignore                  excludes venv, secrets, agent folders, DB, models
  Shared/
    config.py                 paths, constants, limits
    db.py                     SQLite connection, full schema, backup, restore
    modeling.py               features matrix, metrics, model builders, path helper
    utils.py                  logging, PKT time, JSON helpers
  Machine_Learning/
    Data/                     Raw, Processed, Training, Validation, Testing, Metadata, Quarantine
    Data_Collection/
      Source_Discovery/source_registry.py   records 12 investigated sources
      Web_Collectors/amis_collector.py      official AMIS Punjab Layyah wheat collector
      API_Collectors/pakdatahub_collector.py  authorised API importer (needs API key)
    Preprocessing/preprocess.py            quality checks, splits, coverage, monthly table
    Preprocessing/validate_dataset.py      dataset validation report
    Feature_Engineering/build_features.py  observation-based features and targets
    EDA/eda.py                             statistics, stationarity, plots
    Training/train.py                      validation, selection, test evaluation, artifacts
    Evaluation/evaluate.py                 consolidated evaluation report
    Models/Production/                     active_model.json, production_config.json, *.joblib
    Inference/predict.py                   forecast engine (7-day / 30-day)
    Explainable_AI/explain.py              English + Urdu explanations
    Monitoring/monitor.py                  forecast vs actual reconciliation, drift, retrain decision
    Automation/daily_update.py             collect -> preprocess -> features -> forecast -> retrain
    Notebooks/Local, Google_Colab          experiment notebooks
    Tests/                                 (project-level tests live in top-level Tests/)
  Prediction_Service/
    app.py                    FastAPI app, endpoints, caching, admin token
    start_api.py              uvicorn launcher (127.0.0.1:8000)
    Schemas/schemas.py        response models
  Android_Integration/        JavaScript + JSX demo only (no TypeScript)
    App.jsx, Components/LayyahWheatApp.jsx, Components/ForecastList.jsx
    Services/apiClient.js, JavaScript/format.js
  Database/
    agripredict_wheat.db      SQLite database (WAL)
    Backups/                  database backups
  Config/
    project_config.json       project identity and scope
    model_config.json         model families and search grids
  Scripts/
    verify_environment.py, run_all_tests.py, generate_reports.py, make_notebooks.py,
    freebuff_independence_test.py
  Tests/                      pytest suite (33 tests)
  Reports/
    Environment, Data, Models, Testing, Development, Diagrams/
  Documentation/              this documentation, study notes, viva Q&A
  Deployment/                 Task Scheduler XML and setup guide
  Logs/                       runtime logs (not committed)
  Releases/                   portable ZIP packages and checksums (created at release)
```

## Which files hold real data

| File | Content |
|---|---|
| `Database/agripredict_wheat.db` | raw quotes, daily observations, forecasts, quality problems, model versions |
| `Machine_Learning/Data/Processed/layyah_wheat_daily_valid.csv` | 233 verified observations |
| `Machine_Learning/Data/Processed/layyah_wheat_features.csv` | 233 rows x 26 features + genuine targets |
| `Machine_Learning/Data/Training|Validation|Testing/*.csv` | chronological split files |
| `Machine_Learning/Data/Metadata/*.json` | split, preprocessing, feature and model metadata |
| `Machine_Learning/Evaluation/**` | metrics, comparison table, plots, residuals, path backtest |
| `Machine_Learning/Inference/forecasts/*.json` | latest 7-day and 30-day forecast outputs |
| `Reports/Models/explanation_latest.md/.json` | English + Urdu explanation |
