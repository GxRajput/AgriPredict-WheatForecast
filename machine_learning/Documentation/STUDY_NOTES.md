# Study Notes - Simple English

These notes explain every part of the project in simple words. Use them for the viva and for
your report.

---

## 1. What the project does

The project predicts the wheat price in Layyah Mandi for the next 7 days and the next 30 days.
It uses real official AMIS Punjab prices. It also explains why the forecast goes up or down.

## 2. Machine Learning (ML)

Machine Learning means a computer learns a pattern from examples instead of following fixed
rules written by a person. Here the examples are past wheat prices and the features around them.
The computer learns "when recent prices and momentum look like this, the price after 7 days is
usually that much higher or lower".

## 3. Regression

Regression predicts a number. Price forecasting is regression, not classification.
Classification predicts a class (spam/not spam). That is why accuracy, precision, recall and
F1 are **not** used here. We use MAE, RMSE, MAPE, WAPE, MASE and bias.

## 4. Time-series forecasting

A time series is data in time order. Price on Monday, price on Tuesday, and so on. In time-series
forecasting you must never shuffle the data. The past predicts the future, not the other way.

## 5. Agricultural price prediction

Wheat prices move because of harvest, sowing, rain, government support price, imports, storage
and transport cost. This project predicts only from the price history for now. Weather and
economic data are planned, but they are not collected yet. We do not pretend they are included.

## 6. Data source

AMIS Punjab is the official Agricultural Marketing Information System of the Punjab government.
It publishes a daily wholesale price list for each mandi. Layyah is market id 16 and wheat is
commodity id 1. The price shown is the FQP (modal) price in PKR per 100 kg. We multiply by 0.4
to get PKR per 40 kg, because a maund is 40 kg.

## 7. Web data extraction

The collector sends an HTTP GET to the AMIS page and an HTTP POST with the date. It reads the
HTML table with BeautifulSoup and lxml. It finds the wheat row and reads min, max, FQP and
quantity. It saves the raw quote and a hash. It retries on network errors and keeps a checkpoint
per checked date, so a stopped run can continue later.

## 8. API

An API is a way for one program to ask another program for data. Our FastAPI service answers
HTTP GET requests with JSON. For example `GET /api/v1/forecast/7` returns the 7-day forecast.
Admin actions (collect, retrain, rollback) need a secret token.

## 9. Data cleaning

Data cleaning removes or flags bad values. Our rules check the price range, min <= max, modal
inside min-max, huge jumps against recent values, and huge jumps against close neighbours.
Bad quotes are quarantined, not deleted. They stay in the raw table for audit and are marked
`flagged_outlier`.

## 10. Data verification

We store the source, the original unit, the collection time and a SHA-256 hash. Duplicate dates
are blocked by a unique index. Cross-source verification is not possible yet because the second
source needs a paid API key. So every row is `verified_single_source`, and we say that honestly.

## 11. Database design

SQLite stores everything in one file. Main tables: markets, commodities, sources, raw_quotes,
daily_observations, data_quality_problems, model_versions, forecast_runs, forecast_values,
actual_vs_predicted. Relationships use ids and foreign keys. All SQL uses `?` parameters to stop
SQL injection. WAL mode lets reading and writing happen safely.

## 12. Missing data

Missing calendar days are normal. AMIS does not report Layyah wheat every day. We do not fill
these days with fake prices. A row exists only when a real quote exists. In the models, missing
feature values are filled with the median of the training data only.

## 13. Outliers

An outlier is a value far from the others. Some outliers are real (a market shock). Some are
data entry mistakes. Our neighbour rule found two days in June 2026 with 21,250 PKR/100kg
between days with 9,150. That is almost certainly an entry mistake, so those days are
quarantined. A real gradual rise is not removed.

## 14. EDA (Exploratory Data Analysis)

EDA means looking at the data before modelling. We computed mean, median, min, max, standard
deviation, IQR, changes, volatility, monthly averages, yearly averages, ADF stationarity,
ACF/PACF and feature correlations. We excluded the test period from EDA so EDA cannot leak test
information into modelling decisions.

## 15. Seasonality

Wheat has a sowing season (Nov-Dec) and a harvest season (Apr-May). We add flags and sine/cosine
calendar features. With only three dense data blocks, we cannot prove a strong seasonal pattern.
The features are available for the model to use if they help.

## 16. Stationarity

A stationary series has a stable mean and variance over time. Our price level is not stationary
(ADF p-value 0.79). The day-to-day changes are stationary (p-value 0.00). That is why the model
learns price **ratios** and change features instead of raw price levels.

## 17. Correlation

Correlation measures how two numbers move together, from -1 to +1. It does not prove cause.
A feature can correlate with the target by chance, especially with few rows. We report
correlations but we do not write "X caused the price to rise".

## 18. Feature engineering

Features are the inputs to the model. We made 26:
- lag ratios (price 1-5 reports ago compared with today),
- rolling average change and volatility,
- price compared with the recent mean, high and low,
- momentum over 5 and 10 reports,
- price range,
- month/day season cycles,
- sowing and harvest flags,
- days since the last report,
- last reported arrivals.

All are scale-free, so a model trained on 2019 prices still works at 2026 prices.

## 19. Lag features

A lag feature uses an earlier value. `obs_lag_1 = price_previous / price_today - 1`. If it is
+0.02, the previous price was 2% higher than today. Calendar lags (day -7) and observation lags
(7 reports ago) are different. Our sparse data uses observation lags plus the calendar gap.

## 20. Rolling statistics

Rolling means "over the last N values". Rolling mean shows the recent trend. Rolling standard
deviation shows volatility. Rolling max/min show the recent range. They are computed only from
past values, never from future values.

## 21. Training

Training means fitting model parameters on the training rows. We train one model for 7 days and
one for 30 days. The target is the ratio future price / today's price.

## 22. Validation

Validation is a separate period used to choose the model and its settings. Our validation has 12
genuine observations (2026-08-25 to 2026-09-08). The model with the lowest validation MAE wins.
This choice is locked before the test.

## 23. Testing

Testing uses the untouched test period (2026-09-09 to 2026-09-26, 15 observations). It is used
once, at the end. If we changed the model after seeing test results, the test would no longer be
honest.

## 24. Overfitting

Overfitting means memorising the training data and failing on new data. Signs: great training
score, poor validation/test score. Controls: regularisation (Ridge alpha), shallow trees, leaf
size limits, few features, and small models for small data.

## 25. Underfitting

Underfitting means the model is too simple and misses the pattern. Signs: poor training and poor
validation scores. Controls: better features, a stronger model family, or more data.

## 26. Data leakage

Leakage is when information from the future or from the test set enters training. Examples:
filling missing values using the whole dataset, tuning on the test set, using future prices in
features. We prevent it with causal features, training-only imputation, label-window guards and
a locked test set. Unit tests check that changing future prices does not change past features.

## 27. Hyperparameter tuning

Hyperparameters are settings not learned from data, such as Ridge alpha or tree depth. We try a
small grid on the validation period and keep the best. This is not a full Bayesian search; it is
a justified small grid for a small dataset.

## 28. Walk-forward validation

Walk-forward validation trains on a window, predicts the next window, moves forward and repeats.
It is the correct method for time series. Our dataset is too sparse for many folds, so we used a
single chronological train/validation/test split and a test-origin path backtest. This is a
documented limitation, not a hidden one.

## 29. Selected models

- Ridge Regression (linear): fast, stable, interpretable.
- HistGradientBoosting: non-linear boosting, handles missing values, CPU friendly.
- ExtraTrees: many randomised trees averaged, reduces variance.
- Baselines: naive last price and median historical ratio.

SARIMAX was screened out because our official reporting is too irregular for a stable daily
statistical model.

## 30. Mathematical intuition

Ridge: minimise squared error + alpha × sum of squared coefficients. The penalty stops wild
coefficients when features are correlated.
Boosting: add small trees one by one, each one fixing previous errors; learning rate controls
step size.
ExtraTrees: random split points + averaging many trees = lower variance.

## 31. Evaluation metrics

- MAE: average absolute error in PKR/40kg. Easy to explain.
- RMSE: like MAE but punishes big errors more.
- MAPE: average percentage error.
- WAPE: total absolute error / total actual price.
- MASE: MAE / naive MAE. Below 1 means better than naive.
- Bias: average (prediction - actual). Positive means over-prediction.
- Directional accuracy: share of correct up/down calls.
- R2: share of variance explained; can be negative when the model is worse than the mean.

## 32. Model comparison

We compare every candidate on the same validation rows, then on the same test rows. The table is
saved as CSV and shown in the report. The 7-day winner was Ridge. The 30-day validation winner
was HistGB, but on the test set Ridge had a lower MAE. We report that honestly and do not switch
after seeing the test, because that would be test-set leakage.

## 33. Explainable AI

Explainable AI tells the user which inputs moved the forecast. For Ridge we use exact linear
contributions. For tree models we use permutation importance as an approximate attribution.
The explanation is produced in English and Urdu from the computed numbers. It says clearly that
these are model contributions, not proven causes.

## 34. Model drift

Drift means the world changed and the model is now less accurate. We monitor:
- days since the latest real observation,
- recent error vs validation error,
- price level shift z-score.
If error is much worse, or 30+ new observations arrived, or 90+ days passed, retraining is
triggered.

## 35. Automatic retraining

The daily update stores the new actual price, matches old forecasts to it, computes errors,
refreshes features, and decides whether to retrain. A new model is promoted only if validation
improves. The old model is archived and can be restored with rollback.

## 36. Forecast uncertainty

The forecast is a point estimate plus a 95% interval. The interval uses the standard deviation of
validation errors, with a normal approximation, and widens with lead time. It does not include
policy shocks, strikes, floods or sudden import decisions. We say this clearly.

## 37. Android API integration

The React Native demo calls the Python API and shows the latest price, 7-day and 30-day forecast,
trend, uncertainty, warnings and English/Urdu explanation. The app does not contain model
weights. The ML project runs without the app.

## 38. Deployment

Local deployment is verified: Windows launchers and a FastAPI service on 127.0.0.1. A Task
Scheduler task is prepared but not installed. No cloud deployment was done. Cloud would be needed
for 24/7 operation while the laptop is off, and it needs the owner's approval and possibly money.

## 39. Limitations

- Only 233 genuine observations; coverage 3.28%.
- No data before 2007-05-09 for Layyah.
- 30-day model is weak (MAE 486.44, about 10%).
- Small test set (15 rows).
- Single source; no cross-check yet.
- No weather/economic features.
- Prediction intervals not empirically calibrated yet.
- Android demo not built or run.
- No EXE, no cloud deployment, no scheduled task installed.

## 40. Honest reporting

Never write "99% accurate". Our real numbers are: 7-day MAPE 2.33% on 15 test observations;
30-day MAPE 10.05%. State the sample size. State what was not tested. A supervisor respects
honest limits more than invented success.
