# 14. Windows Execution Guide and Optional EXE

## Launchers

| File | Action |
|---|---|
| `START_PROJECT.bat` | Opens the 20-option menu (`main.py`) |
| `SETUP.bat` | Creates `.venv` and installs requirements |
| `CHECK_ENVIRONMENT.bat` | Writes environment reports |
| `RUN_DATA_COLLECTION.bat` | Collects the latest Layyah wheat quotes |
| `RUN_DATA_VALIDATION.bat` | Validates the dataset |
| `RUN_TRAINING.bat` | Preprocess, features, train |
| `RUN_EVALUATION.bat` | Builds the evaluation report |
| `RUN_PREDICTION.bat` | 7-day and 30-day forecasts |
| `RUN_API.bat` | Starts FastAPI on 127.0.0.1:8000 |
| `RUN_DAILY_UPDATE.bat` | Daily collection + refresh + monitor + conditional retrain |
| `RUN_ALL_TESTS.bat` | pytest suite |

All launchers call `.venv\Scripts\python.exe` directly. No PowerShell activation is needed and
no execution policy is changed.

## Menu (`main.py`)

1 Environment verification, 2 Source discovery, 3 Historical collection, 4 Latest price
collection, 5 Dataset validation, 6 Data cleaning, 7 EDA, 8 Feature engineering, 9 Model
training, 10 Evaluation, 11 Seven-day forecast, 12 Thirty-day forecast, 13 Explanation,
14 Monitoring, 15 Start API, 16 Automatic update, 17 All tests, 18 Reports, 19 Progress, 20 Exit.

## Optional Windows EXE (evaluated, not built)

PyInstaller is the suitable tool: it packages the Python interpreter, scikit-learn, joblib and
the prediction code into one folder. It was **not built** because:

- The project already runs with one `.bat` file on any Windows laptop with Python.
- The EXE would be large (scikit-learn plus pandas, roughly 150-250 MB).
- It would need a separate clean-copy test, and the available time was spent on genuine data,
  model validation and the independence test.

Build steps if needed later:

```
.venv\Scripts\python.exe -m pip install pyinstaller
.venv\Scripts\pyinstaller --noconfirm --clean --name AgriPredictForecast ^
  --add-data "Machine_Learning/Models/Production;Machine_Learning/Models/Production" ^
  --add-data "Machine_Learning/Data/Processed;Machine_Learning/Data/Processed" ^
  --add-data "Database;Database" ^
  Prediction_Service/start_api.py
```

Then copy `.env`, `Database/`, `Machine_Learning/Models/` and `Machine_Learning/Data/` next to
the EXE, test it in a clean folder, and record the result. Do not include secrets or the raw
dataset if redistribution is restricted.

Keep EXE packaging separate from research training dependencies: do not bundle statsmodels,
matplotlib, pytest or ipykernel into the runtime package.
