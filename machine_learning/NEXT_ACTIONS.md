# Next Actions

Updated: 2026-12-30

Note: release packages are in `Releases/` with `SHA256SUMS.txt`. Rebuild them with
`.venv\Scripts\python.exe Scripts\build_release_packages.py` after any change you want to publish.

## Do these first (in order)

1. **Run the long AMIS collection again** when the AMIS server is responsive.
   ```
   .venv\Scripts\python.exe Machine_Learning\Data_Collection\Web_Collectors\amis_collector.py --market-id 16 --start 2007-05-09 --end 2026-12-29 --workers 1 --reverse --delay 0.1
   ```
   It resumes from the saved checkpoint. Then run preprocessing, features and training again:
   ```
   .venv\Scripts\python.exe Machine_Learning\Preprocessing\preprocess.py
   .venv\Scripts\python.exe Machine_Learning\Feature_Engineering\build_features.py
   RUN_TRAINING.bat
   RUN_EVALUATION.bat
   ```
   More genuine data is the single biggest improvement available.

2. **Check the newest price.** The latest verified quote is 2026-10-27 (PKR 4,800 / 40 kg).
   AMIS has published no Layyah wheat quote since then; the forecast shows a STALE_DATA warning.
   When new quotes appear, run `RUN_DATA_COLLECTION.bat` then `RUN_DAILY_UPDATE.bat`.

3. **Install the daily task** (optional): follow `Deployment/TASK_SCHEDULER_SETUP.md`.
   Do this only if you want automatic daily collection on this laptop.

4. **Set an admin token** if you need protected API operations: create `.env` from
   `.env.example` and set `AGRIPREDICT_ADMIN_TOKEN`.

## Optional

- Run the Colab notebook `Machine_Learning/Notebooks/Google_Colab/AgriPredict_Wheat_Forecast_Colab.ipynb`.
- Re-run the local notebooks in VS Code with the `AgriPredict Wheat Forecast ML` kernel.
- Purchase or request a PakDataHub key (free tier) to cross-check AMIS quotes.
- Build the optional Windows EXE (see `Documentation/14_windows_usage_and_exe.md`).
- Add weather and economic features after the full history is collected.
- Build the real React Native app with the FYP team.

## Do not do

- Do not edit the old project at `E:\Wheat_Price_Prediction_Layyah` (it does not exist on this
  computer anyway).
- Do not push this repository to a public host without permission.
- Do not add `.freebuff` into any release package.

## Verify current state

- `PROJECT_PROGRESS.md` - phase status.
- `Reports/Development/project_state.json` - machine-readable state.
- `Reports/Testing/pytest_summary.json` - last test run.
