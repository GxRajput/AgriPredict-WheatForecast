# 18. Troubleshooting, Known Limitations and Future Improvements

## Troubleshooting

| Problem | Cause | Fix |
|---|---|---|
| `'.venv\Scripts\python.exe' is not recognized` | Environment missing | Run `SETUP.bat` |
| `pip` very slow | Slow network, large wheels | Wait; installs run in the background. Use `requirements.txt` only |
| `python` opens Microsoft Store | Windows alias | Always use `.venv\Scripts\python.exe` or the `.bat` launchers |
| `Activate.ps1 cannot be loaded` | PowerShell policy | Do not activate; call the interpreter directly |
| AMIS returns 503 / timeouts | Server load or request blocking | Use `--workers 1 --reverse --delay 0.1`, wait, resume later |
| AMIS HTTPS error | Server certificate/HTTPS not available | Use plain HTTP as documented; never disable TLS in code |
| No new 2026 prices | AMIS has not published a Layyah quote | The engine shows STALE_DATA and the original date; do not invent a price |
| `MODEL_NOT_AVAILABLE` | No trained model | Run training |
| `INSUFFICIENT_VERIFIED_DATA` | Fewer than 150 verified observations | Collect more data |
| `UNSUPPORTED_HORIZON` | A horizon other than 7 or 30 | Use 7 or 30 only |
| API port in use | Another process on 8000 | Set `AGRIPREDICT_API_PORT` and restart |
| `/api/v1/market/history` 500 in an old build | NaN values not JSON compliant | Fixed: NaN converted to null |
| `/api/v1/forecast/summary` 422 in an old build | Route captured by `{horizon}` | Fixed: route is `{horizon:int}` |
| Admin 503 | No admin token | Set `AGRIPREDICT_ADMIN_TOKEN` in `.env` |
| Notebook kernel missing | ipykernel not registered | Run the kernel install command in doc 01 |
| Git shows `.venv` | Gitignore changed | Restore `.gitignore`; never commit `.venv` |
| DB locked during collection | Pipeline ran while collector wrote | Stop the collector before preprocessing (small lock window only) |

## Known limitations (truthful)

1. **Data coverage is low (3.28%).** Only 233 genuine observations are collected. About 7,000
   AMIS dates from 2007 to 2026 remain.
2. **No data before 2007-05-09.** The AMIS online archive for Layyah starts then; the older
   AMIS report excludes Layyah.
3. **30-day model is weak.** Test MAE 486 PKR/40kg, bias -486, negative R2.
4. **Small validation and test sets** (12 and 15 observations). Metrics have wide uncertainty.
5. **Single source.** No independent cross-check yet (PakDataHub needs a key).
6. **No weather, economic or policy features.** Tables exist but are empty.
7. **Irregular reporting.** Weekend/holiday gaps are real, not missing data errors.
8. **Prediction intervals** use a normal approximation with validation residual sigma; empirical
   coverage is not yet measured.
9. **No cloud automation.** Local Task Scheduler only; laptop must be on.
10. **Android demo not built or run on a device.**
11. **No EXE built.**
12. **No retraining has been triggered by real new data yet** because no new genuine quotes
    arrived after training.

## Future improvements

1. Finish the 2007-2026 collection in batches, then retrain and re-evaluate.
2. Add a second independent source (PakDataHub or official Punjab yearbooks) for cross-checks.
3. Add weather (rainfall, temperature) and economic (USD/PKR, fuel, inflation) features with
   publication dates; keep them only if validation improves.
4. Add prediction interval calibration (conformal or quantile models) once enough labelled
   forecasts exist.
5. Add a proper walk-forward evaluation over several years of history.
6. Build the real React Native app with the FYP team, with HTTPS and app-level auth.
7. Optional Windows EXE for the prediction service.
8. Cloud deployment with persistent storage, only with owner approval.
9. Add Urdu numbers/date formatting in the app, and accessibility labels.
10. Add automated data-quality alerts (email or dashboard) when freshness exceeds 7 days.
