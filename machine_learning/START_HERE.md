# START HERE - AgriPredict Wheat Forecast ML

This guide is for the project owner (BS Computer Science student). Follow the steps in order.
All commands are run from the project folder unless stated otherwise.

Project folder: `G:\Machine Learning Model\AgriPredict_WheatForecast_ML`

---

## 1. Open the project in VS Code

1. Open VS Code.
2. Click **File > Open Folder** and select `G:\Machine Learning Model\AgriPredict_WheatForecast_ML`.
   (Or right-click the folder in Explorer and choose **Open with Code**.)
3. Install these VS Code extensions if they are missing:
   - Python (Microsoft)
   - Jupyter (Microsoft)
   - Mermaid Preview (optional, for diagrams)

## 2. Select the Python interpreter

1. Press `Ctrl+Shift+P`.
2. Type **Python: Select Interpreter**.
3. Choose `.venv\Scripts\python.exe` (Python 3.10.11, 64-bit).

If `.venv` does not exist, double-click `SETUP.bat`. It creates the environment and installs
the tested dependencies.

## 3. Check the environment

- Double-click `CHECK_ENVIRONMENT.bat`, or run:
  `.venv\Scripts\python.exe Scripts\verify_environment.py`
- Reports go to `Reports\Environment\`.

## 4. Start the project menu

Double-click `START_PROJECT.bat` (or run `.venv\Scripts\python.exe main.py`). The menu has
20 options: environment, source discovery, collection, validation, cleaning, EDA, features,
training, evaluation, 7-day forecast, 30-day forecast, explanation, monitoring, API,
automatic update, tests, reports, progress, exit.

## 5. Collect data

- Latest prices: menu option 4, or `RUN_DATA_COLLECTION.bat`.
- Full history (resumable): open a terminal in the project and run:
  ```
  .venv\Scripts\python.exe Machine_Learning\Data_Collection\Web_Collectors\amis_collector.py --market-id 16 --start 2007-05-09 --end 2026-12-29 --workers 1 --reverse --delay 0.1
  ```
  It saves a checkpoint after every date, so you can stop and restart safely. The AMIS
  server is often slow (about 2-6 seconds per date) and sometimes blocks repeated requests;
  wait and restart later if it does.

## 6. Prepare the dataset

Run menu option 5 (validation) then 6 (cleaning) then 8 (features), or:
```
RUN_DATA_VALIDATION.bat
.venv\Scripts\python.exe Machine_Learning\Preprocessing\preprocess.py
.venv\Scripts\python.exe Machine_Learning\Feature_Engineering\build_features.py
```

## 7. Train and evaluate

```
RUN_TRAINING.bat
RUN_EVALUATION.bat
```
Training takes about 15-30 seconds on this laptop. Results:
- `Machine_Learning\Evaluation\Metrics\`
- `Machine_Learning\Evaluation\Comparison\model_comparison_test.csv`
- `Reports\Models\evaluation_report.md`
- `Machine_Learning\Models\Production\active_model.json`

## 8. Generate forecasts

Menu options 11 and 12, or:
```
RUN_PREDICTION.bat
```
Forecast JSON files are saved in `Machine_Learning\Inference\forecasts\`.

## 9. Explanations

Menu option 13:
```
.venv\Scripts\python.exe Machine_Learning\Explainable_AI\explain.py
```
Read `Reports\Models\explanation_latest.md` (English and Urdu).

## 10. Start the web GUI and API

- **Web GUI:** double-click `RUN_GUI.bat` and open <http://127.0.0.1:8000/>.
  The dashboard shows the latest verified price, 7-day and 30-day forecasts, a chart,
  price history, English and Urdu explanations, model results and data health.
- **API docs:** `RUN_GUI.bat` and `RUN_API.bat` start the same service, so open
  <http://127.0.0.1:8000/docs> while it runs.
Test endpoints:
```
curl http://127.0.0.1:8000/health
curl http://127.0.0.1:8000/api/v1/forecast/7
```
Stop the service with `Ctrl+C`.

## 11. React Native demo

The demo source is in `Android_Integration\` (JavaScript + JSX only). It is a demonstration
for the future AgriPredict Android app; the ML project works without it.
Read `Documentation\13_react_native_integration.md` before connecting it.

## 12. Daily automatic update

- Manual run: `RUN_DAILY_UPDATE.bat`.
- Scheduled run: follow `Deployment\TASK_SCHEDULER_SETUP.md` (you must install it yourself).

## 12.1 Deploy the web GUI (cloud)

- Read `Deployment\DEPLOYMENT_GUIDE.md` for Docker, Render, Railway and Hugging Face Spaces steps.
- First build the self-contained folder:
  ```
  .venv\Scripts\python.exe Scripts\build_deploy_bundle.py
  ```
  It creates `Releases\AgriPredict_Deploy\` with the GUI, API, trained models, database,
  `Dockerfile` and host configs. Push or upload that folder to your host.
- A public cloud deployment needs your hosting account and login. It was prepared and
  tested locally from the bundle, but not published.

## 13. Run all tests

Double-click `RUN_ALL_TESTS.bat`. Expected result: 33 passed.

## 14. Google Colab (optional)

`Machine_Learning\Notebooks\Google_Colab\AgriPredict_Wheat_Forecast_Colab.ipynb` is ready but
was not executed. Instructions are inside the notebook.

## 15. Move the project to another laptop

1. Copy the whole folder **without** `.venv` (the environment is machine-specific).
2. Run `SETUP.bat` on the new laptop.
3. Copy the database `Database\agripredict_wheat.db` and models `Machine_Learning\Models\`
   if you want your collected data and trained models.
4. Run `CHECK_ENVIRONMENT.bat`, then `START_PROJECT.bat`.

## 16. Remove FreeBuff safely

1. Close the FreeBuff application.
2. Delete the `.freebuff` folder inside the project if it exists.
3. Delete nothing else. No project file references `.freebuff`.
4. Run `RUN_ALL_TESTS.bat` to confirm the project still works.
5. The recorded clean-copy test is in `Reports\Testing\freebuff_independence_test.md`.

## 17. Demonstrate to your supervisor

1. Show `README.md` data table and the model results.
2. Run `RUN_TRAINING.bat` live (about 20 seconds).
3. Run `RUN_PREDICTION.bat` and show the 7-day forecast JSON.
4. Show `Reports\Models\explanation_latest.md` (English + Urdu).
5. Start `RUN_API.bat` and open `/docs`.
6. Show `Reports\Diagrams\architecture.md`.
7. Show `FINAL_TESTING_REPORT.md` (33 tests passed) and the honest 30-day limitation.

## Remaining limitations (tell your supervisor)

- Only 233 genuine observations are collected. The AMIS archive has about 7,000 dates from
  2007 to 2026; collection is slow and still in progress.
- The 30-day model has a test MAE of 486 PKR/40kg (about 10%). It is not production-grade yet.
- No weather or economic features are used.
- PakDataHub needs a paid/free API key for its own data; not purchased.
- Task Scheduler installation and public cloud publishing need your account; they are prepared but not done.
