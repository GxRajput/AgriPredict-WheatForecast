# 07. Model Research, Screening and Selection

## Candidates considered

| Candidate | Family | Decision | Reason |
|---|---|---|---|
| Naive last price | baseline | Kept as baseline | Required reference; hard to beat on short horizons in stable markets |
| Median historical ratio | baseline | Kept as baseline | Simple scale-free benchmark |
| Ridge Regression | linear | **Selected (Model_01)** | Stable with few rows, fast on CPU, interpretable coefficients |
| HistGradientBoosting | gradient boosting | **Selected (Model_02)** | Handles non-linearity, missing values, small data, CPU friendly |
| ExtraTrees | tree ensemble | **Selected (Model_03)** | Robust variance reduction, no GPU, fast |
| Random Forest | tree ensemble | Not selected | ExtraTrees covers the same family with faster training |
| SARIMA / SARIMAX | statistical | Screened out | Official Layyah reporting is irregular; a continuous daily series cannot be estimated reliably. Not enough consecutive observations |
| ETS | statistical | Screened out | Needs regular frequency; same reason |
| XGBoost / LightGBM / CatBoost | boosting | Not installed | Extra dependencies; HistGradientBoosting gives the same family with scikit-learn only |
| LSTM / GRU / TCN / Transformer | deep learning | Screened out | Need far more data and GPU time; 233 genuine observations are not enough |
| Chronos / Chronos-Bolt / TimesFM / Moirai | foundation models | Screened out | Very large downloads, CPU inference cost, no evidence of gain on one short irregular series, and no pretrained weights allowed without download |
| N-BEATS / N-HiTS | deep learning | Screened out | Same data limitation |

The original proposal named Chronos-T5-Small, XGBoost and Seasonal Naive as candidates. The
supervisor approved model changes, so the final selection is evidence-based, not proposal-based.
No candidate is claimed to have been tested if it was only screened on paper.

## Why three model families

The project needs at least three meaningful candidates. Ridge, gradient boosting and a tree
ensemble are genuinely different:
- Ridge learns a linear relationship with regularisation.
- HistGradientBoosting learns non-linear splits with boosting.
- ExtraTrees averages many randomised trees.

All three train in seconds on this CPU and all three are explainable with coefficients or
permutation importance.

## Training design

- Target: price ratio (future genuine price / current price).
- Direct multi-horizon models: one model for 7 days, one for 30 days.
- Hyperparameter search:
  - Ridge: alpha in {0.1, 1, 10, 100}
  - HistGradientBoosting: three grids (depth 3/4/6, learning rate 0.03/0.05, 300-500 iterations)
  - ExtraTrees: two grids (depth None/8, leaf 2/3)
- Selection rule: lowest validation MAE for each horizon.
- Selection locked before any test evaluation.
- Production model refitted on train + validation after selection.
- Fixed random seed 42 for reproducibility.

## Mathematical intuition (short)

- Ridge minimises squared error plus `alpha * sum(beta^2)`. The penalty keeps coefficients
  small when features are correlated, which matters with few rows.
- Gradient boosting fits trees one at a time, each tree correcting the previous ensemble's
  error. Shrinkage (learning rate) and leaf limits control overfitting.
- ExtraTrees splits at random thresholds and averages many deep trees. Averaging reduces
  variance; random splits reduce correlation between trees.

## Rejected for this dataset

Deep learning and foundation models were rejected because the genuine dataset has 233
observations with long gaps, no GPU, and a strict independence requirement. That is a data
limitation, not a claim that those models are bad in general.
