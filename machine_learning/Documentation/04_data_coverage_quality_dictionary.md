# 04. Data Coverage, Quality, Data Dictionary and Authentication

## Coverage (honest numbers)

Source: `Reports/Data/coverage_yearwise.csv`, `coverage_summary.json`.

| Year | Calendar days (from first obs) | Verified observations | Coverage |
|---|---|---|---|
| 2007 | 237 | 37 | 15.61% |
| 2008-2018 | - | 0 | 0% |
| 2019 | 365 | 94 | 25.75% |
| 2020-2025 | - | 0 | 0% |
| 2026 (to 2026-10-27) | 300 | 102 | 34.00% |
| **Total** | **7,112** | **233** | **3.28%** |

Other measures:

- Duplicate dates: 0
- Longest gap between observations: 4,213 days (2007 to 2019; collection for the middle years is
  not complete yet)
- Mean gap: 30.65 days; median gap: 1 day (reporting is dense inside each block)
- Earliest genuine observation: 2007-05-09
- Latest genuine observation: 2026-10-27
- Monthly observations saved: `Machine_Learning/Data/Processed/layyah_wheat_monthly.csv`

The low coverage is real. AMIS does not publish a Layyah wheat quote every calendar day, and
the long middle period was not downloaded because of AMIS server limits. No missing price was
invented, interpolated or substituted from another market.

## Quality rules (`preprocess.py`)

1. Price must be inside the allowed range (200 to 20,000 PKR per 40 kg).
2. Minimum price must not exceed maximum price.
3. Modal price must lie between minimum and maximum.
4. A quote more than 2.5x or less than 0.4x the recent 5-observation median is suspect.
5. A single-observation change above 100% is noted.
6. A quote more than 2.0x or less than 0.5x the median of its close neighbours (3 before and
   3 after inside the same reporting block) is quarantined. This catches isolated AMIS entry
   errors such as 2026-06-29/30 (21,250 PKR/100kg) between normal 9,150 quotes.

Result: 8 quarantined quotes. Examples:

| Date | Price per 40 kg | Reason |
|---|---|---|
| 2026-06-29 | 8,500 | neighbours about 3,660; suspect local jump 2.3x |
| 2026-06-30 | 8,500 | same entry repeated; suspect local jump |
| 2026-11-12 | 16,400 | 3.4x the neighbours (about 4,800); suspect entry |

Quarantined quotes stay in `raw_quotes` for audit, get `verification_status='flagged_outlier'`
in `daily_observations`, and are never used in features, training, evaluation or as the
"latest actual price".

## Data dictionary (main files)

`layyah_wheat_daily_valid.csv` / `daily_observations`:

| Field | Meaning |
|---|---|
| `obs_date` | Date of the official quote (YYYY-MM-DD) |
| `min_40kg`, `max_40kg` | Minimum and maximum price that day, PKR per 40 kg |
| `price_40kg` | Modal (FQP) price, PKR per 40 kg = official per-100kg x 0.4. **Forecast target base.** |
| `quantity` | Market arrivals in maunds when AMIS publishes them (often blank) |
| `unit_original` | Always `PKR per 100 kg` for this source |
| `source_key` | `amis_punjab_web` |
| `verification_status` | `verified_single_source` or `flagged_outlier` |
| `revision` | Number of recorded corrections for the row |

`layyah_wheat_features.csv` (26 features, one row per verified observation):

| Field | Meaning |
|---|---|
| `obs_lag_1..5` | Price k observations ago divided by today's price, minus 1 (scale-free) |
| `roll_ret_mean_3/5` | Mean of the last 3/5 observation-to-observation returns |
| `roll_ret_std_3/5/10` | Standard deviation of recent returns (volatility) |
| `price_vs_mean_5/10` | Today's price relative to the 5/10-observation mean |
| `high_5`, `low_5` | Distance from the recent 5-observation high/low |
| `momentum_5/10` | Price 5/10 observations ago relative to today |
| `range_pct_5` | Recent 5-observation trading range divided by its mean |
| `month_sin/cos`, `doy_sin/cos`, `quarter` | Calendar season cycles |
| `is_rabi_sowing`, `is_rabi_harvest` | Wheat sowing (Nov-Dec) and harvest (Apr-May) flags |
| `days_since_prev_obs` | Calendar days since the previous report (freshness) |
| `last_quantity` | Last published arrivals, carried forward |
| `y_h7`, `y_h30` | Genuine future price at about +7 / +30 days (evaluation target) |
| `y_h7_ratio`, `y_h30_ratio` | Target divided by today's price (model training target) |

## Historical corrections and authentication

- Duplicate ingestion is prevented by a unique index on (market, commodity, date).
- Corrections are recorded in `historical_corrections`; the raw quote is never overwritten.
- Each raw quote stores a SHA-256 `payload_hash` and the source key for audit.
- One source cannot independently confirm itself. No cross-source confirmation exists yet
  because PakDataHub needs a key; every observation is therefore marked
  `verified_single_source` and that limitation is stated in reports.
- Prices are never mixed across definitions: only wholesale modal (FQP) price is used. Retail,
  support price, flour, seed and straw prices are out of scope.
