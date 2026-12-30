# USER ACTIONS REQUIRED

Everything below needs the project owner. Nothing here blocks normal use of the project.

## 1. Run the long data collection when you have time (most important)

The AMIS server is slow and sometimes blocks repeated requests. Collection resumes from the
checkpoint, so run it in short sessions:

```
cd "G:\Machine Learning Model\AgriPredict_WheatForecast_ML"
.venv\Scripts\python.exe Machine_Learning\Data_Collection\Web_Collectors\amis_collector.py --market-id 16 --start 2007-05-09 --end 2026-12-29 --workers 1 --reverse --delay 0.1
```

If it starts failing every date, stop it, wait 30-60 minutes, and run it again later.

After collection finishes or reaches 2025, run:

```
.venv\Scripts\python.exe Machine_Learning\Preprocessing\preprocess.py
.venv\Scripts\python.exe Machine_Learning\Feature_Engineering\build_features.py
RUN_TRAINING.bat
RUN_EVALUATION.bat
RUN_PREDICTION.bat
```

## 2. Set an admin token (only if you need admin API actions)

```
copy .env.example .env
notepad .env
```

Set a long random `AGRIPREDICT_ADMIN_TOKEN`. Never commit `.env` to Git.

## 3. Install the daily scheduled task (optional)

Follow `Deployment\TASK_SCHEDULER_SETUP.md`. It needs no administrator rights, but it changes
your scheduled tasks, so only you should decide. The task was not installed.

## 4. Run the Jupyter notebooks (optional)

Open the local notebooks in VS Code and select the kernel **AgriPredict Wheat Forecast ML**.
The notebooks were written before the final feature redesign and have not been re-run since.
Run cell by cell and check the output, because the project has changed since then.

## 5. Google Colab (optional)

The Colab notebook is ready but was not executed. It needs your Google account.

## 6. PakDataHub cross-check (optional, needs a key)

Free tier: 500 calls/month, last year of data; full history is paid. If you get a key, put
`PAKDATAHUB_API_KEY=...` in `.env` and run:

```
.venv\Scripts\python.exe Machine_Learning\Data_Collection\API_Collectors\pakdatahub_collector.py
```

This gives a second independent copy of AMIS quotes for quality checks. It does **not** make
the data independent of AMIS, because PakDataHub republishes AMIS.

## 7. Android demo (optional)

The React Native demo is source only. Building and running it needs Node, Android Studio and a
device. Follow `Documentation\13_react_native_integration.md`.

## 8. Cloud deployment (optional, needs your approval and accounts)

No cloud service was purchased or deployed. Free tiers sleep and lose storage, so a reliable
deployment needs a paid or always-on host. Decide later.

## 9. Tell your supervisor these facts

- The project is at `G:\Machine Learning Model\AgriPredict_WheatForecast_ML` because this PC has
  no E: drive.
- 233 genuine AMIS observations are collected; 7-day test MAE is 96.50 PKR/40kg (2.33%).
- The 30-day model is weak (MAE 486.44, 10.05%) and more data is needed.
- 33 automated tests pass; the FreeBuff independence clean-copy test passes all 11 steps.
- Task Scheduler, Colab, Android build, EXE and cloud deployment are prepared but not executed.
