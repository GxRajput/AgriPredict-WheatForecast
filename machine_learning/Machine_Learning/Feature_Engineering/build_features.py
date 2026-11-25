"""Feature engineering for Layyah wheat price forecasting (observation-based).

Official AMIS reporting for Layyah is sparse and irregular: prices are reported
on market days only and not every calendar day. Features are therefore built on
the sequence of genuine observations inside dense reporting segments
(gaps > MAX_GAP_DAYS start a new segment). All relative features are
scale-free (ratios / percentage changes), so patterns stay meaningful across
price levels and years (e.g. 2019 vs 2026).

Targets are genuine AMIS observations only:
    y_h(t)  = first verified observed price on or after date t+h within a wait
              tolerance (h=7: 5 days, h=30: 7 days), same segment only.
    y_h_ratio = y_h / current price  (scale-free training target)

Features at date t use only observations up to and including t.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from Shared.config import METADATA, PROCESSED
from Shared.utils import pkt_now_iso, write_json

MAX_GAP_DAYS = 45          # break in reporting segments
MIN_SEGMENT_OBS = 8        # segments smaller than this are archived, not used for modelling
LAGS = [1, 2, 3, 4, 5]
HORIZONS = {"h7": (7, 5), "h30": (30, 7)}

FEATURE_COLUMNS = (
    [f"obs_lag_{k}" for k in LAGS]
    + ["roll_ret_mean_3", "roll_ret_std_3", "roll_ret_mean_5", "roll_ret_std_5", "roll_ret_std_10",
       "price_vs_mean_5", "price_vs_mean_10", "high_5", "low_5", "momentum_5", "momentum_10",
       "range_pct_5", "month_sin", "month_cos", "doy_sin", "doy_cos", "quarter",
       "is_rabi_sowing", "is_rabi_harvest", "days_since_prev_obs", "last_quantity"]
)


def load_observations() -> pd.DataFrame:
    path = PROCESSED / "layyah_wheat_daily_valid.csv"
    if not path.exists():
        raise SystemExit("Processed dataset not found. Run preprocessing first.")
    df = pd.read_csv(path, parse_dates=["obs_date"]).sort_values("obs_date").reset_index(drop=True)
    return df


def add_segments(df: pd.DataFrame) -> pd.DataFrame:
    d = df.copy()
    gap = d["obs_date"].diff().dt.days.fillna(0)
    d["segment_id"] = (gap > MAX_GAP_DAYS).cumsum()
    counts = d.groupby("segment_id")["obs_date"].transform("count")
    d["segment_size"] = counts
    d["usable"] = counts >= MIN_SEGMENT_OBS
    return d


def _segment_features(g: pd.DataFrame) -> pd.DataFrame:
    g = g.copy().reset_index(drop=True)
    p = g["price_40kg"].astype(float)
    r = p.pct_change().replace([np.inf, -np.inf], np.nan)
    for k in LAGS:
        g[f"obs_lag_{k}"] = (p.shift(k) / p) - 1.0
    g["roll_ret_mean_3"] = r.rolling(3, min_periods=2).mean()
    g["roll_ret_std_3"] = r.rolling(3, min_periods=2).std()
    g["roll_ret_mean_5"] = r.rolling(5, min_periods=2).mean()
    g["roll_ret_std_5"] = r.rolling(5, min_periods=2).std()
    g["roll_ret_std_10"] = r.rolling(10, min_periods=3).std()
    g["price_vs_mean_5"] = (p / p.rolling(5, min_periods=2).mean()) - 1.0
    g["price_vs_mean_10"] = (p / p.rolling(10, min_periods=3).mean()) - 1.0
    g["high_5"] = (p.rolling(5, min_periods=2).max() / p) - 1.0
    g["low_5"] = (p.rolling(5, min_periods=2).min() / p) - 1.0
    g["momentum_5"] = (p / p.shift(5)) - 1.0
    g["momentum_10"] = (p / p.shift(10)) - 1.0
    g["range_pct_5"] = (p.rolling(5, min_periods=2).max() - p.rolling(5, min_periods=2).min()) / p.rolling(5, min_periods=2).mean()
    g["days_since_prev_obs"] = g["obs_date"].diff().dt.days.fillna(1).astype(float)
    # market-level geometry is the same calendar in every period
    month = g["obs_date"].dt.month
    doy = g["obs_date"].dt.dayofyear
    g["month_sin"] = np.sin(2 * np.pi * month / 12.0)
    g["month_cos"] = np.cos(2 * np.pi * month / 12.0)
    g["doy_sin"] = np.sin(2 * np.pi * doy / 365.25)
    g["doy_cos"] = np.cos(2 * np.pi * doy / 365.25)
    g["quarter"] = g["obs_date"].dt.quarter.astype(float)
    g["is_rabi_sowing"] = month.isin([11, 12]).astype(float)
    g["is_rabi_harvest"] = month.isin([4, 5]).astype(float)
    g["last_quantity"] = g["quantity"].ffill()
    return g


def _add_targets(g: pd.DataFrame) -> pd.DataFrame:
    g = g.copy().reset_index(drop=True)
    dates = g["obs_date"].values
    prices = g["price_40kg"].astype(float).values
    for name, (h, tol) in HORIZONS.items():
        target = np.full(len(g), np.nan)
        for i in range(len(g)):
            lo = dates[i] + np.timedelta64(h, "D")
            hi = dates[i] + np.timedelta64(h + tol, "D")
            mask = (dates >= lo) & (dates <= hi)
            if mask.any():
                target[i] = float(prices[np.argmax(mask)])
        g[f"y_{name}"] = target
        g[f"y_{name}_ratio"] = target / prices
    return g


def build_observation_features(obs: pd.DataFrame) -> pd.DataFrame:
    """Pure function: genuine observation rows -> engineered features + genuine targets.

    No file access, so it is directly testable. Rows from reporting segments with
    fewer than MIN_SEGMENT_OBS observations are dropped.
    """
    seg = add_segments(obs.sort_values("obs_date").reset_index(drop=True))
    parts = []
    for sid, g in seg.groupby("segment_id"):
        if len(g) >= MIN_SEGMENT_OBS:
            f = _add_targets(_segment_features(g))
            f["segment_id"] = sid
            parts.append(f)
    return pd.concat(parts, ignore_index=True) if parts else seg.head(0).copy()


def build_feature_dataset() -> dict:
    obs = load_observations()
    seg = add_segments(obs)
    feats = build_observation_features(obs)
    keep = (["obs_date", "price_40kg", "min_40kg", "max_40kg", "quantity", "segment_id"] + FEATURE_COLUMNS
            + ["y_h7", "y_h7_ratio", "y_h30", "y_h30_ratio"])
    feats = feats.sort_values("obs_date").reset_index(drop=True)
    feats[keep].to_csv(PROCESSED / "layyah_wheat_features.csv", index=False)
    # segments summary
    seg_summary = (seg.groupby("segment_id")
                   .agg(start=("obs_date", "min"), end=("obs_date", "max"), observations=("obs_date", "count"))
                   .reset_index())
    seg_summary["usable"] = seg_summary["observations"] >= MIN_SEGMENT_OBS
    seg_summary.to_csv(METADATA / "reporting_segments.csv", index=False)
    info = {
        "generated_at": pkt_now_iso(),
        "feature_count": len(FEATURE_COLUMNS), "features": FEATURE_COLUMNS,
        "feature_design": "observation-based, scale-free (ratios / percent changes) with calendar season features",
        "max_gap_days_for_segment": MAX_GAP_DAYS, "min_segment_observations": MIN_SEGMENT_OBS,
        "rows": int(len(feats)),
        "usable_segments": int(seg_summary["usable"].sum()),
        "rows_with_y_h7": int(feats["y_h7"].notna().sum()),
        "rows_with_y_h30": int(feats["y_h30"].notna().sum()),
        "horizons": {k: {"h": v[0], "wait_tolerance_days": v[1]} for k, v in HORIZONS.items()},
        "target_definition": "first verified observation on or after t+h within tolerance, same reporting segment; training target is ratio y/current price",
        "leakage_guard": "features use only observations at or before date t; targets are strictly later genuine observations",
    }
    METADATA.mkdir(parents=True, exist_ok=True)
    write_json(METADATA / "feature_metadata.json", info)
    return info


if __name__ == "__main__":
    print(build_feature_dataset())
