# FreeBuff Independence Test (clean copy)

Run at: 2026-12-29T17:40:10+05:00
Clean copy: `C:\Users\nmc\AppData\Local\Temp\agripredict_clean`
Overall: **PASS**

| Step | Status | Notes |
|---|---|---|
| clean_copy_exists | PASS | clean copy exists and excludes .venv, .freebuff, _probe, caches, logs |
| freebuff_dir_absent | PASS | no .freebuff directory inside the clean copy |
| imports | PASS | all documented runtime imports |
| database_initialization | PASS | SQLite schema initializes without the original environment |
| automated_tests | PASS | pytest suite in the clean copy |
| preprocessing_pipeline | PASS | quality checks and splits from the copied genuine dataset |
| feature_pipeline | PASS | feature dataset rebuilt in the clean copy |
| trained_model_inference | PASS | loads copied production model artifacts and produces a forecast |
| explanation_generation | PASS | English + Urdu explanation in the clean copy |
| local_prediction_service | PASS | FastAPI service starts and /health answers in the clean copy |
| freebuff_reference_scan | PASS | no runtime source or config file refers to FreeBuff |

## Method

- The clean copy excludes `.venv`, `.freebuff`, `_probe`, Python caches, logs and releases.
- A new virtual environment was created and the documented requirements were installed.
- Real pipeline, inference, explanation, API startup and test commands were executed in the copy.
- Runtime source and config files were scanned for FreeBuff references (docs and reports excluded).

## Conclusion

The project runs in a clean copy without the agent directory, the original virtual environment or any FreeBuff runtime.
