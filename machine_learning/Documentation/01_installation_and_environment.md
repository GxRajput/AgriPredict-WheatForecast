# 01. Installation and Python Environment Guide

## Verified computer (2026-12-29)

| Item | Value |
|---|---|
| Operating system | Windows 10 Pro 19045, 64-bit |
| Processor | Intel Core i5-4570S, 4 cores / 4 logical processors |
| RAM | about 16.6 GB |
| Free disk space | about 90 GB on drive G: (the requested E: drive does not exist on this PC) |
| Python | 3.10.11, 64-bit |
| Git | 2.56.0 |
| VS Code | 1.151.1 |
| Time zone | Pakistan Standard Time (UTC+5) |
| Internet | AMIS Punjab reachable over HTTP only; HTTPS fails |

The requested folder `E:\AgriPredict_WheatForecast_ML` could not be created because this
computer has no E: drive. The project was created at
`G:\Machine Learning Model\AgriPredict_WheatForecast_ML` and the user was told.

## Virtual environment

Location: `.venv\` inside the project. Always run its Python directly:

```
.venv\Scripts\python.exe <script>
```

Do not activate PowerShell `Activate.ps1` if the execution policy blocks it. The `.bat`
launchers call the interpreter directly.

## Dependency groups

| File | Contents |
|---|---|
| `requirements.txt` | core: numpy, pandas, requests, beautifulsoup4, lxml, openpyxl, xlrd, matplotlib, scipy, statsmodels, scikit-learn, joblib, psutil, tzdata, python-dotenv |
| `requirements-training.txt` | scikit-learn, scipy, statsmodels, joblib, matplotlib |
| `requirements-service.txt` | fastapi, uvicorn, httpx, pydantic |
| `requirements-development.txt` | pytest, ipykernel, nbformat, nbclient, nbconvert |
| `requirements-lock.txt` | full pinned list from the working environment |

Install (only when `.venv` is missing):

```
SETUP.bat
```

or manually:

```
py -3.10 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-service.txt -r requirements-development.txt
```

`SETUP.bat` does not use `sudo`, changes no system policy, and installs only inside the
project's `.venv`.

## Jupyter kernel

Registered as **AgriPredict Wheat Forecast ML** (kernel name `agripredict_wheat`):

```
.venv\Scripts\python.exe -m ipykernel install --user --name agripredict_wheat --display-name "AgriPredict Wheat Forecast ML"
```

Notebooks:
- `Machine_Learning/Notebooks/Local/00_Environment_Verification.ipynb`
- `Machine_Learning/Notebooks/Local/01_Data_Preparation_and_EDA.ipynb`
- `Machine_Learning/Notebooks/Local/02_Model_Training_and_Evaluation.ipynb`
- `Machine_Learning/Notebooks/Google_Colab/AgriPredict_Wheat_Forecast_Colab.ipynb` (not executed)

## Environment report files

- `Reports/Environment/system_verification.json`
- `Reports/Environment/system_verification.md`

Regenerate them with:

```
CHECK_ENVIRONMENT.bat
```
