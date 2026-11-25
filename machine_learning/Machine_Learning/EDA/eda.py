"""Exploratory Data Analysis for Layyah Mandi wheat prices (observation-based, test period isolated)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from statsmodels.graphics.tsaplots import plot_acf, plot_pacf
from statsmodels.tsa.stattools import adfuller

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from Shared.config import EDA_DIR, METADATA, PROCESSED
from Shared.utils import setup_logger, write_json

PLOTS = EDA_DIR / "Visualizations"
STATS = EDA_DIR / "Statistics"


def _save(fig, name):
    PLOTS.mkdir(parents=True, exist_ok=True)
    fig.tight_layout(); fig.savefig(PLOTS / name, dpi=120); plt.close(fig)


def run_eda(log=None) -> dict:
    log = log or setup_logger("eda", "pipeline.log")
    obs = pd.read_csv(PROCESSED / "layyah_wheat_daily_valid.csv", parse_dates=["obs_date"]).sort_values("obs_date")
    meta = json.loads((METADATA / "split_metadata.json").read_text(encoding="utf-8"))
    test_start = pd.Timestamp(meta["test"]["start"])
    tv = obs[obs["obs_date"] < test_start].copy()
    STATS.mkdir(parents=True, exist_ok=True); PLOTS.mkdir(parents=True, exist_ok=True)
    s = tv["price_40kg"].astype(float)
    stats = {
        "analysis_period": {"start": str(tv["obs_date"].min().date()), "end": str(tv["obs_date"].max().date()),
                            "observations": int(len(tv)), "note": "held-out test observations are excluded from EDA decisions"},
        "mean": round(float(s.mean()), 2), "median": round(float(s.median()), 2), "min": round(float(s.min()), 2),
        "max": round(float(s.max()), 2), "std": round(float(s.std()), 2), "variance": round(float(s.var()), 2),
        "q1": round(float(s.quantile(0.25)), 2), "q3": round(float(s.quantile(0.75)), 2),
        "iqr": round(float(s.quantile(0.75) - s.quantile(0.25)), 2), "skewness": round(float(s.skew()), 3),
        "mean_absolute_change_40kg": round(float(s.diff().abs().mean()), 2),
        "mean_absolute_pct_change": round(float(s.pct_change().abs().mean() * 100), 3),
    }
    tv["month"] = tv["obs_date"].dt.month; tv["year"] = tv["obs_date"].dt.year
    monthly = tv.groupby("month")["price_40kg"].agg(["mean", "median", "std", "count"]).round(2)
    monthly.to_csv(STATS / "monthly_seasonality.csv")
    yearly = tv.groupby("year")["price_40kg"].agg(["mean", "median", "std", "count"]).round(2)
    yearly.to_csv(STATS / "yearly_summary.csv")
    feats = pd.read_csv(PROCESSED / "layyah_wheat_features.csv", parse_dates=["obs_date"])
    seg_col = feats.groupby("segment_id")["obs_date"].agg(["min", "max", "count"]).sort_values("count", ascending=False)
    stats["segments"] = [{"segment_id": int(i), "start": str(r["min"].date()), "end": str(r["max"].date()), "count": int(r["count"])} for i, r in seg_col.iterrows()]
    dense = feats[feats["segment_id"] == seg_col.index[0]] if len(seg_col) else feats
    daily = dense.set_index("obs_date")["price_40kg"].asfreq("D").ffill().dropna()
    adf_level = adfuller(daily.values, autolag="AIC") if len(daily) > 20 else None
    d1 = daily.diff().dropna()
    adf_diff = adfuller(d1.values, autolag="AIC") if len(d1) > 20 else None
    stats["stationarity"] = {
        "series": f"daily carry-forward of largest dense segment ({len(daily)} days)",
        "adf_level_pvalue": round(float(adf_level[1]), 6) if adf_level else None,
        "adf_diff_pvalue": round(float(adf_diff[1]), 6) if adf_diff else None,
        "conclusion": ("Level series non-stationary / differenced series stationary" if adf_level and adf_diff and adf_level[1] > 0.05 and adf_diff[1] < 0.05 else "Mixed or insufficient data"),
    }
    stats["autocorrelation_diff_lags"] = {str(k): round(float(d1.autocorr(lag=k)), 4) for k in [1, 2, 3, 7, 14, 30] if len(d1) > k}
    cols_meta = json.loads((METADATA / "feature_metadata.json").read_text(encoding="utf-8"))
    ftv = feats[(feats["obs_date"] < test_start)].dropna(subset=["y_h7_ratio"])
    corr = ftv[cols_meta["features"]].corrwith(ftv["y_h7_ratio"]).sort_values(key=lambda x: x.abs(), ascending=False)
    corr.to_csv(STATS / "feature_correlation_target_ratio_h7.csv")
    stats["feature_correlation_with_y_h7_ratio"] = {k: round(float(v), 4) for k, v in corr.items()}
    write_json(STATS / "eda_summary.json", stats)

    fig, ax = plt.subplots(figsize=(12, 4.2))
    ax.plot(obs["obs_date"], obs["price_40kg"], lw=1.0, marker="o", ms=2.5, color="#1f6f4a")
    t_series = obs[obs["obs_date"] >= test_start]
    ax.scatter(t_series["obs_date"], t_series["price_40kg"], color="red", s=18, label="Held-out test observations")
    ax.set_title("Layyah Mandi wheat wholesale modal price (PKR per 40 kg), verified AMIS observations")
    ax.set_xlabel("Date"); ax.set_ylabel("PKR per 40 kg"); ax.legend(); ax.grid(alpha=0.3)
    _save(fig, "price_history.png")

    fig, ax = plt.subplots(figsize=(9, 4))
    if len(tv) > 2:
        tv.boxplot(column="price_40kg", by="month", ax=ax, grid=False)
    ax.set_title("Monthly distribution of wheat price, train+validation"); ax.set_xlabel("Month"); ax.set_ylabel("PKR per 40 kg"); fig.suptitle("")
    _save(fig, "monthly_boxplot.png")

    fig, ax = plt.subplots(figsize=(9, 3.8))
    ax.bar(monthly.index.astype(str), monthly["mean"], color="#2e7d32")
    ax.set_title("Average wheat price by month (train+validation)"); ax.set_xlabel("Month"); ax.set_ylabel("Mean PKR per 40 kg"); ax.grid(axis="y", alpha=0.3)
    _save(fig, "monthly_mean.png")

    fig, ax = plt.subplots(figsize=(7, 3.8))
    ax.bar(yearly.index.astype(str), yearly["mean"], color="#1565c0")
    ax.set_title("Average wheat price by year (train+validation)"); ax.set_xlabel("Year"); ax.set_ylabel("Mean PKR per 40 kg"); ax.grid(axis="y", alpha=0.3)
    _save(fig, "yearly_mean.png")

    if len(d1) > 5:
        fig, ax = plt.subplots(figsize=(9, 3.5))
        ax.plot(d1.index, d1.values, lw=0.8, color="#b71c1c")
        ax.set_title("Daily price changes in largest dense reporting segment (PKR per 40 kg)"); ax.set_xlabel("Date"); ax.set_ylabel("Daily change"); ax.grid(alpha=0.3)
        _save(fig, "daily_changes.png")
        fig, axes = plt.subplots(1, 2, figsize=(10, 3.5))
        maxlag = min(30, max(1, len(d1) // 3))
        plot_acf(d1, lags=maxlag, ax=axes[0]); plot_pacf(d1, lags=maxlag, ax=axes[1], method="ywm")
        axes[0].set_title("ACF of daily price changes"); axes[1].set_title("PACF of daily price changes")
        _save(fig, "acf_pacf_differences.png")

    top = list(stats["feature_correlation_with_y_h7_ratio"].items())[:12]
    fig, ax = plt.subplots(figsize=(9, 4.5))
    ax.barh([k for k, _ in top][::-1], [v for _, v in top][::-1], color="#6a1b9a")
    ax.set_title("Top feature correlations with 7-day price-ratio target"); ax.set_xlabel("Pearson correlation"); ax.grid(axis="x", alpha=0.3)
    _save(fig, "feature_correlation.png")
    log.info("EDA complete: %s records (train+validation), plots in %s", len(tv), PLOTS)
    return stats


if __name__ == "__main__":
    print(json.dumps(run_eda(), indent=2, default=str))
