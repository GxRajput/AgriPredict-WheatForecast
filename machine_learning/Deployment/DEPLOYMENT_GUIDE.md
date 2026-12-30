# Deploy the AgriPredict web dashboard on a free host

The dashboard is a FastAPI app (Python) with a SQLite database and trained model files.
Use **Render (free web service)** or **Hugging Face Spaces (free Docker Space)**.
Vercel is not used: its serverless functions cannot keep the SQLite database file or
run the daily model learning job.

## 1. Build the deploy bundle

```bash
.venv/Scripts/python.exe Scripts/build_deploy_bundle.py
```

This writes `Releases/AgriPredict_Deploy/` with the web GUI, API, models, database,
processed data, Dockerfile and `render.yaml`.

## 2. Push the bundle to GitHub

```bash
cd Releases/AgriPredict_Deploy
git init
git add .
git commit -m "Deploy AgriPredict dashboard"
git branch -M main
git remote add origin https://github.com/<your-user>/<your-repo>.git
git push -u origin main
```

## 3a. Render (recommended free option)

1. Create a free account at https://render.com and connect GitHub.
2. Choose **New > Blueprint**, pick the repository. Render reads `render.yaml`.
3. Wait for the build (`pip install -r requirements-service.txt`) and open the URL.

The free service sleeps when idle, so the first open can take about one minute.

## 3b. Hugging Face Spaces (free Docker option)

1. Create a free account at https://huggingface.co.
2. Create a new **Space** with **Docker** as the SDK (blank template).
3. Upload the files of `Releases/AgriPredict_Deploy/` to the Space repository.
4. The Space builds the Dockerfile and opens the dashboard.

## 4. Daily learning

On a normal computer or Docker container with a writable disk, set:

```
AGRIPREDICT_AUTO_UPDATE=1
```

The app then fetches new Layyah wheat quotes (AMIS Punjab and AgriBazaar), saves
them in the database, retrains the models when a new price arrives, and refreshes
the 7-day and 30-day forecasts. `RUN_GUI.bat` already sets this variable.
Free hosts like Render do not keep disk changes, so the bundled data is shown and
forecast dates still move forward from today.

## 5. Run locally (no hosting)

Run `RUN_GUI.bat`, then open http://127.0.0.1:8000/.

## Optional: manual update without the GUI

```bash
.venv/Scripts/python.exe Machine_Learning/Automation/daily_update.py
```

Task Scheduler setup is described in `Deployment/TASK_SCHEDULER_SETUP.md`.
