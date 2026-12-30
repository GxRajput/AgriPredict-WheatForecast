# Windows Task Scheduler Setup (per-user, no administrator rights)

This installs a daily task that runs the AgriPredict update at 18:30 Pakistan time.
The task was **not installed** during development. Installing it changes the user's scheduled
tasks, so the owner must do it or approve it.

## Option A - Command line (recommended)

1. Open **Command Prompt** (not PowerShell) in the project folder.
2. Check the XML path and the working directory inside the XML. It currently points to
   `G:\Machine Learning Model\AgriPredict_WheatForecast_ML`. If you move the project, edit the
   XML `WorkingDirectory` first.
3. Register the task:
   ```
   schtasks /Create /TN "AgriPredict Wheat Forecast ML\Daily Update" /XML "Deployment\AgriPredict_Daily_Update.xml" /F
   ```
4. Test it immediately:
   ```
   schtasks /Run /TN "AgriPredict Wheat Forecast ML\Daily Update"
   ```
5. Check the result:
   ```
   schtasks /Query /TN "AgriPredict Wheat Forecast ML\Daily Update" /V /FO LIST
   type Logs\daily_update_scheduled.log
   ```
6. Remove it later:
   ```
   schtasks /Delete /TN "AgriPredict Wheat Forecast ML\Daily Update" /F
   ```

## Option B - Task Scheduler app

1. Open **Task Scheduler**.
2. **Action > Import Task...** and choose `Deployment\AgriPredict_Daily_Update.xml`.
3. Confirm the trigger (daily 18:30), the action (cmd.exe /c run_daily_update_silent.bat) and
   the working directory.
4. Save and run it once manually to test.

## Notes

- The task runs only while the user is logged in and the laptop is on.
- `RunOnlyIfNetworkAvailable` is true because collection needs internet.
- The task does not need administrator rights.
- Change the trigger time if AMIS publishes Layyah prices earlier or later.
- Daily updates are safe to run repeatedly: duplicates are prevented and old dates are never
  overwritten.
- If the AMIS server is down, the run logs the failure and keeps the last verified price.
