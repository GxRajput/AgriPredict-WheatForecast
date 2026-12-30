# Viva Questions and Answers (100+)

Answers use the real project files, data and metrics. Where a result is weak, the answer says so.

## A. Project overview (Q1-Q10)

**Q1. What is this project?**
AgriPredict Wheat Forecast ML. It predicts the wheat wholesale price in Layyah Mandi, Punjab, Pakistan, for the next 7 days and the next 30 days. It also explains the forecast in English and Urdu and serves it through an API and a mobile demo.

**Q2. Why Layyah Mandi?**
Layyah is a wheat-growing district in south Punjab. A local forecast is more useful to local farmers and traders than a national average. The project uses only Layyah Mandi as the target market.

**Q3. What is the target variable?**
The wheat modal wholesale price in PKR per 40 kg (one maund). AMIS Punjab publishes PKR per 100 kg, so the project multiplies by 0.4.

**Q4. Why only 7-day and 30-day horizons?**
These match the user need: short-term selling decisions and monthly planning. The API rejects any other horizon with error code UNSUPPORTED_HORIZON.

**Q5. Is this one project or part of an older one?**
It is a fully separate project. The old project was never opened or modified. The requested path was `E:\AgriPredict_WheatForecast_ML`, but this PC has no E: drive, so the project lives at `G:\Machine Learning Model\AgriPredict_WheatForecast_ML`.

**Q6. What technologies are used?**
Python 3.10 for data collection, machine learning and the FastAPI service. SQLite for storage. JavaScript and JSX only (no TypeScript) for the React Native demo. Jupyter notebooks for study. Git for local version control.

**Q7. Does the project depend on FreeBuff at runtime?**
No. FreeBuff and `.freebuff` are not imported or needed. A clean-copy test copies only project source to a new folder, creates a new virtual environment, and runs 11 steps. All 11 steps pass.

**Q8. What is the main result?**
On the untouched test period (n=15): 7-day Ridge MAE 96.50 PKR/40 kg (MAPE 2.33%) and 30-day HistGradientBoosting MAE 486.44 PKR/40 kg (MAPE 10.05%). The 7-day result is strong; the 30-day result is weak and reported honestly.

**Q9. What is the latest forecast?**
From the latest verified price of 4800 PKR/40 kg on 2026-10-27: 7-day average 4887.85 (+3.22%), 30-day average 5051.13 (+9.12%). The forecast shows a STALE_DATA warning because the newest quote is 47 days old at forecast time.

**Q10. What are the main limitations?**
Sparse official reporting (233 verified quotes over 2007-2026, 3.28% day coverage), a weak 30-day model, no weather or economic data collected, and several optional items not executed (scheduled task, Android build, EXE, cloud).

## B. Data sources (Q11-Q20)

**Q11. Where does the data come from?**
AMIS Punjab (Agricultural Marketing Information System), official government daily wholesale price page. The Layyah wheat page uses market id 16 and commodity id 1. The site is HTTP only.

**Q12. Is the data genuine?**
Yes. Every price is a quote parsed from the AMIS page. No price is invented, smoothed into fake days, or copied from another mandi.

**Q13. How was the collector built?**
`amis_collector.py` sends the date form to AMIS, parses the wheat row for Layyah, and stores raw quotes and daily observations in SQLite. It saves CSV checkpoints, commits every 2 dates, retries failed dates up to 3 times, and skips dates already checked.

**Q14. Why is the collection not complete from 2007 to 2026?**
The AMIS server is slow and sometimes blocks repeated requests. The full range is about 7,000 dates. Collection is resumable: run it again later and it continues from the `amis_dates_checked` checkpoint.

**Q15. What is the date coverage?**
241 raw quotes, 233 verified observations, 8 quarantined. First verified 2007-05-09, latest 2026-10-27. Coverage is 3.28% of calendar days since the first quote.

**Q16. Why is the data so sparse?**
AMIS often has no Layyah wheat quote on a date (weekend, holiday, no trade, or not reported). The project treats a missing day as "not reported", not as a data error.

**Q17. What are the dense reporting segments?**
Three groups where quotes are close together: 2007-05-09..2007-06-23 (37 quotes), 2019-01-04..2019-04-30 (94 quotes), 2026-06-30..2026-10-27 (102 quotes). A gap of more than 45 days starts a new segment.

**Q18. Why use segments?**
Because a lag feature must not jump across a two-year gap. Within a segment, the previous quote is a meaningful neighbour.

**Q19. What other sources were researched?**
12 sources were registered (for example Pakistan Bureau of Statistics, FAO, World Bank, PakDataHub, Agmarknet-type portals). Only AMIS was used as the price source because the others do not give a genuine, free, historic Layyah wheat wholesale series.

**Q20. What about PakDataHub?**
It is an optional cross-check. It needs an API key that was not purchased. It also republishes AMIS, so it would not be an independent source.

## C. Database (Q21-Q26)

**Q21. What database is used?**
SQLite with WAL mode, 22 tables, managed by `Shared/db.py`.

**Q22. Name the key tables.**
`raw_quotes`, `daily_observations`, `markets`, `commodities`, `sources`, `forecast_runs`, `forecast_values`, `actual_vs_predicted`, `model_versions`, `historical_corrections`, `retraining_events`.

**Q23. How do you prevent duplicate rows?**
Unique indexes on the natural keys (for example market + commodity + date + source for observations). Tests check that a second insert does not add a row.

**Q24. How is backup done?**
SQLite online backup API (`db.backup_database`), tested. Restore is also tested.

**Q25. How do you handle a bad quote?**
It is quarantined, not deleted. The raw quote stays in the archive with `verification_status` set to `flagged_outlier`. The processed pipeline excludes it.

**Q26. Give an example of a quarantined quote.**
2026-06-29 and 2026-06-30 quoted 8500 PKR/40 kg against neighbours near 4500. 2026-11-12 quoted 16400 against neighbours near 4900. These are 8 rows in total.

## D. Quality and preprocessing (Q27-Q35)

**Q27. What quality rules exist?**
Six rules: positive price, plausible range, modal between min and max, jump against recent median, centred-neighbourhood median check, and source/date validity.

**Q28. Why is the outlier rule "centred neighbourhood median"?**
A single odd quote can be compared with the median of its nearest valid neighbours before and after it. If it deviates far from both sides, it is flagged.

**Q29. Does preprocessing fill missing days?**
No. An early draft carried the last price forward to every calendar day. That created fake daily data. The final design keeps only genuine observation rows.

**Q30. How are missing feature values handled?**
Median imputation inside each model pipeline, fitted on training rows only.

**Q31. How are missing targets handled?**
A row is used for training only when a genuine future observation exists inside its split. The 233 feature rows give 215 rows with a 7-day target and 160 rows with a 30-day target.

**Q32. What are the processed outputs?**
`Data/Processed/` CSV files for verified observations, monthly table, calendar series with `observed` flag, and train/validation/test splits.

**Q33. What is the data dictionary?**
`Documentation/04_data_coverage_quality_dictionary.md`: every column, unit, source and allowed range.

**Q34. How do you show that prices are not fabricated?**
Every target is a real AMIS quote linked to its date and segment. Code review and tests check that targets come from observed rows only. The raw archive keeps all quotes, including quarantined ones.

**Q35. What is the unit conversion?**
AMIS publishes PKR per 100 kg. The project multiplies by 0.4 to get PKR per 40 kg. Example: 12,000 PKR/100 kg -> 4,800 PKR/40 kg.

## E. EDA (Q36-Q42)

**Q36. What does the EDA cover?**
Statistics, seasonality, correlation, market analysis and charts. It uses only train and validation rows.

**Q37. How is the test period kept out of EDA?**
The EDA code filters rows before the test start date (2026-09-09). So test prices cannot influence decisions.

**Q38. What are the main statistics (train + validation)?**
Mean 1991.31 PKR/40 kg, median 1280, min 422, max 4380, standard deviation 1436.39, mean absolute change 34.02 (3.094%).

**Q39. Is the level series stationary?**
No. An ADF test on the level gives p = 0.792, so the null of a unit root is not rejected. The first difference gives p = 0.000, so the change series is stationary. This is why ratio targets are used.

**Q40. Why does price level matter for modelling?**
The price rose from about 1,000 in 2007 to about 4,800 in 2026. An absolute model trained on older prices would be biased. A ratio target (future / current) removes the level.

**Q41. What seasonality exists?**
Wheat prices follow the Rabi harvest cycle (harvest around April-May) and sowing season (November-December). EDA charts show the rise after harvest and the fall around harvest.

**Q42. Are weather or economic factors used?**
No. The schema and documentation have a place for them, but no weather or economic data was collected. This is listed as future work.

## F. Features and leakage (Q43-Q50)

**Q43. How many features are there?**
26 features in 233 rows.

**Q44. Name the feature groups.**
Observation-lag ratios (5), recent return mean and volatility over 3/5/10 observations, position against 5/10-observation mean and high/low, 5-observation range, momentum over 5/10 observations, month and day-of-year sine/cosine, quarter, sowing and harvest flags, days since previous report, last published arrivals.

**Q45. Why "scale-free" features?**
Ratios and momentum work at 1,000 PKR in 2007 and 4,800 PKR in 2026. Absolute price levels as features would break when the level shifts.

**Q46. What are the targets?**
`y_h7_ratio = price at first verified observation on/after t+7 / price at t`, allowed up to 5 extra days and inside the same segment. `y_h30_ratio` uses t+30 with up to 7 extra days.

**Q47. Why direct ratio targets instead of recursive forecasting?**
With sparse data, recursive one-step models would compound errors and would need prices on days that do not exist. A direct ratio model learns "price is about 1.03x today" for each horizon.

**Q48. How is leakage prevented?**
Every feature at date t uses only observations at or before t. A test rebuilds the data with future prices multiplied by 3 and checks that earlier features do not change. Training rows are dropped if their label window crosses the train end.

**Q49. Why drop rows whose label window crosses the split?**
Because the label would come from validation or test. That is leakage.

**Q50. Can the test period influence feature choice?**
No. Features are fixed before the test evaluation, and the test is used once.

## G. Splits and models (Q51-Q63)

**Q51. What are the splits?**
Chronological and segment-aware: train 182 observations (2007-05-09..2026-08-24), validation 12 (2026-08-25..2026-09-08), test 15 (2026-09-09..2026-09-26).

**Q52. Why chronological and not random?**
Time series must not train on the future. A random split would leak future information.

**Q53. What are the model families?**
Model_01 Ridge regression (linear). Model_02 HistGradientBoosting (gradient boosting). Model_03 ExtraTrees (tree ensemble).

**Q54. What baselines are used?**
Naive last price (predict today's price) and median historical ratio (today's price times median ratio).

**Q55. Why three families?**
They learn different things: linear with regularisation, non-linear boosted trees, and averaged randomised trees. All three train in seconds on this CPU and are explainable.

**Q56. Why was SARIMAX rejected?**
Official Layyah reporting is irregular. A continuous daily series cannot be estimated reliably from 233 irregular points, so SARIMAX was screened out on paper and with data checks.

**Q57. Why not LSTM, Transformer or foundation models like Chronos or TimesFM?**
233 observations are too few. They also need large downloads, CPU time and pretrained weights, and there is no evidence of gain on one short irregular series.

**Q58. What hyperparameters were tuned?**
Ridge: alpha in {0.1, 1, 10, 100}. HistGB: three grids (depth 3/4/6, learning rate 0.03/0.05, 300-500 iterations). ExtraTrees: two grids (depth None/8, leaf size 2/3).

**Q59. How was the final model selected?**
Lowest validation MAE per horizon. Selection was locked before any test evaluation. Production model refitted on train + validation.

**Q60. Which models were selected?**
7-day: Ridge (validation MAE 165.914). 30-day: HistGradientBoosting (validation MAE 125.733).

**Q61. What is the random seed?**
42, fixed for reproducibility.

**Q62. How long does training take?**
About 15.6 seconds on the test laptop (Intel i5-4570S, 4 cores, 16 GB RAM, no GPU).

**Q63. Where are the model artifacts stored?**
`Models/Production/` with `active_model.json`, plus version v1.0.0 recorded in the database.

## H. Evaluation results (Q64-Q76)

**Q64. What metrics are reported?**
MAE, RMSE, MAPE, sMAPE, WAPE, directional accuracy, mean forecast bias, and interval coverage. Sample size n is always shown.

**Q65. What is MAE?**
Mean absolute error: average |forecast - actual| in PKR per 40 kg.

**Q66. What is MAPE?**
Mean absolute percentage error: average |forecast - actual| / actual x 100.

**Q67. What is WAPE?**
Weighted absolute percentage error: sum|error| / sum|actual| x 100. It is more stable than MAPE when actuals are small.

**Q68. Validation MAE comparison for h7?**
naive 243.33, median_ratio 243.33, ridge 165.91, histgb 187.93, extra_trees 203.24 (n=12).

**Q69. Validation MAE comparison for h30?**
naive 200.00, median_ratio 228.99, ridge 169.91, histgb 125.73, extra_trees 175.25 (n=12).

**Q70. Test metrics for the selected 7-day model (Ridge, n=15)?**
MAE 96.503, RMSE 149.203, MAPE 2.333%, WAPE 2.288%, directional accuracy 28.57%, bias +54.134.

**Q71. Test metrics for the selected 30-day model (HistGB, n=15)?**
MAE 486.436, RMSE 504.808, MAPE 10.05%, WAPE 10.064%, directional accuracy 14.29%, bias -486.436, R2 -129.31.

**Q72. Why is R2 negative for h30?**
R2 compares the model with the mean of the test period. With n=15 and a strong price rise in the test window, the 30-day model under-predicts badly, so it is worse than the mean. This is honest evidence that the 30-day model is weak.

**Q73. Compare the 7-day model with baselines on test.**
Ridge MAE 96.50 beats naive 146.67, median_ratio 146.67, histgb 142.08 and extra_trees 115.34. It has the lowest MAE but low directional accuracy (28.57% vs 57.14% for naive), because it predicts small consistent rises.

**Q74. Compare the 30-day model with baselines on test.**
HistGB MAE 486.44 beats naive 662.67 and median_ratio 694.75, but Ridge 275.22 and ExtraTrees 326.03 did better on test even though they lost on validation. The rule was locked on validation, so the project keeps HistGB and reports the gap.

**Q75. What is the path evaluation?**
The forecast path from day 1 to day 30 is built by geometric interpolation between the day-7 and day-30 ratios. Over 15 test origins (450 points): path MAE 257.713, day-1 37.42, day-7 96.50, day-30 486.44.

**Q76. What are the prediction intervals?**
95% normal intervals using the validation residual standard deviation: sigma 174.49 for 7 days and 167.39 for 30 days. They are approximate and labelled as such.

## I. Forecasting engine and API (Q77-Q86)

**Q77. How is a forecast made?**
Take the latest verified observation, build its 26-feature row, predict the 7-day ratio and the 30-day ratio, and multiply by the current price. The 30-day path is geometric interpolation between the day-7 and day-30 ratios, anchored at today's price.

**Q78. What is the current forecast path?**
7-day: min 4821.76, max 4954.43, mean 4887.85, trend increasing, +3.22%. 30-day: min 4821.76, max 5237.52, mean 5051.13, trend increasing, +9.12%.

**Q79. What does STALE_DATA mean?**
The newest verified quote is older than the freshness limit (47 days at forecast time), so the forecast is based on an old price. The API still returns a forecast but with the warning.

**Q80. What does the API use?**
FastAPI with Uvicorn, bound to 127.0.0.1:8000. It reads from SQLite and the production models.

**Q81. List the public endpoints.**
`/health`, `/api/v1/market/latest`, `/api/v1/market/history`, `/api/v1/forecast/7`, `/api/v1/forecast/30`, `/api/v1/summary`, `/api/v1/explanation`, `/api/v1/model/info`, `/api/v1/data/quality`, `/api/v1/system/status`.

**Q82. What happens for `/api/v1/forecast/14`?**
HTTP 400 with error code UNSUPPORTED_HORIZON. The route accepts only 7 and 30.

**Q83. How are admin endpoints protected?**
They need the `X-Admin-Token` header that matches `AGRIPREDICT_ADMIN_TOKEN` in `.env`. If no token is configured, they return 503 ADMIN_NOT_CONFIGURED.

**Q84. Name the admin endpoints.**
Collect, preprocess/validate, retrain, rollback and monitor triggers. They were tested for the 503 and token checks.

**Q85. Why bind to 127.0.0.1?**
It is safer: only the local machine can reach the API. For a phone demo, the user can change the bind address knowingly.

**Q86. Which endpoints were verified?**
All 10 public endpoints returned 200 in a local smoke test, recorded in `Logs/api_smoke.log`. The 400 and 503 paths were tested in pytest.

## J. Explainable AI and Urdu (Q87-Q92)

**Q87. How does explainable AI work?**
For Ridge, exact linear contributions (coefficient x feature value). For tree models, approximate contributions (permutation importance x standardised deviation from the mean). For baselines, recent momentum and freshness.

**Q88. Is the explanation a cause?**
No. It shows which features pushed the forecast up or down. It does not prove why the price moves. The text says this in English and Urdu.

**Q89. What does the latest explanation say?**
7-day up factors: month cycle (month_sin=-0.866, about +62.68 PKR/40 kg), harvest flag (0.0, about +23.4), 10-report momentum (-0.0244, about +14.86). Down factor: day-of-year cycle (doy_sin=-0.9012, about -11.09).

**Q90. Where is the explanation stored?**
`Reports/Models/explanation_latest.md` and `.json`, and served by `/api/v1/explanation`.

**Q91. How is Urdu handled?**
The Urdu text is generated as a template in Urdu script from the same top factors, with numbers and feature names. It is stored as UTF-8. It was checked in the file, but not reviewed by a native Urdu speaker.

**Q92. Is there any risk in the Urdu text?**
Yes, wording quality should be checked by a native speaker. The meaning is structured to match the English text.

## K. Automation, monitoring and security (Q93-Q99)

**Q93. What does the daily update do?**
`daily_update.py` runs collect (last 7 days), preprocess, features, forecast refresh, monitoring, and conditional retraining with rollback. It ran manually on 2026-12-29.

**Q94. Is the Task Scheduler task installed?**
No. The XML, a silent `.bat` and a setup guide are ready in `Deployment/`. Installing changes the user's scheduled tasks, so only the user should do it.

**Q95. How does conditional retraining work?**
Monitoring computes rolling error and data freshness. If a trigger fires (for example error above threshold or enough new data), a challenger is trained. It is promoted only if its validation MAE is better; otherwise the champion is kept (rollback).

**Q96. How does rollback work?**
The previous active model is archived before promotion. A rollback restores the archived champion and updates `active_model.json` and the database.

**Q97. Where are secrets stored?**
In `.env`, which is gitignored. `.env.example` shows the variable names. No secret is in the repository or in the release packages.

**Q98. What is the security review result?**
Admin endpoints are token protected, API binds to localhost, `.env` and database backups are excluded from Git, and release packages exclude secrets, `.venv`, `.git` and logs.

**Q99. What monitoring is recorded?**
`Reports/Models/monitoring_latest.json`: latest data date, staleness, rolling error, and retraining trigger status.

## L. React Native, deployment, testing and process (Q100-Q108)

**Q100. Describe the React Native demo.**
It is in `Android_Integration/` in JavaScript and JSX only: `App.jsx`, components, a JavaScript service layer that calls the FastAPI endpoints. It is source code and was not built or run on a device.

**Q101. Why was the Android app not built?**
A build needs Node, Android Studio and a device or emulator. This was not part of the executed work. The setup steps are in `Documentation/13_react_native_integration.md`.

**Q102. What are the Windows launchers?**
11 `.bat` files at the root (SETUP, START_PROJECT, RUN_DATA_COLLECTION, RUN_DATA_VALIDATION, RUN_TRAINING, RUN_EVALUATION, RUN_PREDICTION, RUN_API, RUN_DAILY_UPDATE, RUN_ALL_TESTS, CHECK_ENVIRONMENT). `main.py` gives a 20-option menu.

**Q103. Was an EXE built?**
No. It was evaluated only. Running from `.venv` with the `.bat` files was chosen as simpler.

**Q104. Is the project deployed to the cloud?**
No. No account was purchased and no cloud deployment was done.

**Q105. How many automated tests are there?**
33 pytest tests, all passed (3.42 s): database, data quality, features and leakage, models, forecasting, API, automation, and tools.

**Q106. What is the FreeBuff independence test?**
`Scripts/freebuff_independence_test.py` copies only project source to a clean temp folder, creates a new venv, installs requirements, runs the pipeline steps, runs tests, and checks there is no FreeBuff reference. All 11 steps pass. Reports: `Reports/Testing/freebuff_independence_test.json/.md`.

**Q107. What was not done?**
Full AMIS history download, PakDataHub cross-check (no key), notebook re-run after redesign, Task Scheduler install, Colab run, Android build, EXE build, cloud deployment. Each one is listed with its reason in `USER_ACTIONS_REQUIRED.md`.

**Q108. If you had more time, what would you do first?**
Finish the AMIS collection to get a dense 2019-2026 series, then re-train and re-test. More real observations is the single largest improvement for the weak 30-day model. After that, add weather and arrival data as features.
