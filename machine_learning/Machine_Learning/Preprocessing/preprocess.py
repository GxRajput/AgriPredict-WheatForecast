"""Preprocessing pipeline: data quality checks, processing, coverage, splits.

Reads verified daily observations from SQLite, applies documented quality rules,
builds a calendar-indexed series for features, saves processed datasets and
chronological train / validation / test files.

Usage:
    .venv/Scripts/python.exe Machine_Learning/Preprocessing/preprocess.py
"""
from __future__ import annotations

import json
import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from Shared import db
from Shared.config import (AMIS_FIRST_DATE, DATASET_TEST, DATASET_TRAIN, DATASET_VALID, METADATA,
                           MIN_OBSERVATIONS_FOR_TRAINING, PRICE_MAX_40KG, PRICE_MIN_40KG, PROCESSED,
                           REPORTS, TARGET_MARKET, TEST_FRACTION_DAYS, VALID_FRACTION_DAYS)
from Shared.utils import pkt_now_iso, setup_logger, write_json

TARGET_MARKET_ID = 16
COMMODITY_ID = 1
UNIT_FACTOR = 0.4  # PKR per 100 kg -> PKR per 40 kg


def load_observations(con) -> pd.DataFrame:
    df = db.query_df(
        """SELECT obs_date, market_id, min_40kg, max_40kg, price_40kg, quantity, unit_original,
                  source_key, verification_status, revision
           FROM daily_observations
           WHERE market_id=? AND commodity_id=? ORDER BY obs_date""",
        (TARGET_MARKET_ID, COMMODITY_ID),
    )
    if df.empty:
        return df
    df["obs_date"] = pd.to_datetime(df["obs_date"])
    return df.reset_index(drop=True)


def quality_checks(con, df: pd.DataFrame, log) -> tuple[pd.DataFrame, list[dict]]:
    problems: list[dict] = []
    df = df.copy()
    df["quality_flag"] = ""
    df["is_valid_price"] = True

    def add(idx, issue_type, desc, severity="medium"):
        problems.append({"obs_date": df.loc[idx, "obs_date"].date().isoformat(), "problem_type": issue_type,
                         "description": desc, "severity": severity})

    prev = None
    recent: list[float] = []
    for i in df.index:
        r = df.loc[i]
        p = float(r["price_40kg"])
        issues = []
        if not (PRICE_MIN_40KG <= p <= PRICE_MAX_40KG):
            issues.append("price_out_of_range")
        if r["min_40kg"] is not None and r["max_40kg"] is not None:
            if float(r["min_40kg"]) > float(r["max_40kg"]):
                issues.append("min_greater_than_max")
            elif not (float(r["min_40kg"]) - 0.01 <= p <= float(r["max_40kg"]) + 0.01):
                issues.append("modal_outside_min_max")
        # Suspect single-observation jump vs recent median (structural change guard)
        if len(recent) >= 5:
            med = float(np.median(recent[-5:]))
            if med > 0 and (p > 2.5 * med or p < 0.4 * med):
                issues.append("suspect_jump_vs_recent_median")
        if prev is not None and abs(p - prev) / prev > 1.0:
            issues.append("single_day_change_over_100pct")
        if issues:
            df.at[i, "quality_flag"] = ";".join(issues)
            for it in issues:
                add(i, it, f"price_40kg={p} flagged {it} (prev_obs={prev})", "high" if "jump" in it else "medium")
            if "suspect_jump_vs_recent_median" in issues or "price_out_of_range" in issues:
                df.at[i, "is_valid_price"] = False
        prev = p
        recent.append(p)

    # Centered neighbourhood check inside each reporting segment.
    # A genuine market move is usually gradual; a single quote that is more than
    # 2x (or below 0.5x) of its close neighbours is a suspect data entry and is
    # quarantined, not silently corrected. This catches isolated AMIS entry
    # errors that are not visible in a trailing median.
    d = df.copy()
    gap = d["obs_date"].diff().dt.days.fillna(0)
    d["segment_id"] = (gap > 45).cumsum()
    for _sid, g in d.groupby("segment_id"):
        if len(g) < 5:
            continue
        p = g["price_40kg"].astype(float)
        neigh = []
        for i in range(len(p)):
            idx = [j for j in range(max(0, i - 3), min(len(p), i + 4)) if j != i]
            neigh.append(float(np.median(p.iloc[idx]))) if idx else neigh.append(float("nan"))
        for i, med in enumerate(neigh):
            if not np.isfinite(med) or med <= 0:
                continue
            idxl = g.index[i]
            ratio = float(p.iloc[i]) / med
            if ratio > 2.0 or ratio < 0.5:
                issue = "suspect_local_median_jump"
                if issue not in (df.at[idxl, "quality_flag"] or ""):
                    df.at[idxl, "quality_flag"] = ";".join(filter(None, [df.at[idxl, "quality_flag"], issue]))
                    df.at[idxl, "is_valid_price"] = False
                    add(idxl, issue, f"price_40kg={p.iloc[i]} vs centred neighbourhood median {med:.1f} (ratio {ratio:.2f}); quarantined as suspect entry", "high")

    # Persist problems (replace previous preprocessing run records)
    con.execute("DELETE FROM data_quality_problems WHERE problem_type NOT LIKE 'collection_%'")
    now = pkt_now_iso()
    for pb in problems:
        con.execute(
            "INSERT INTO data_quality_problems (obs_date, problem_type, description, severity, resolved, detected_at) VALUES (?,?,?,?,?,?)",
            (pb["obs_date"], pb["problem_type"], pb["description"], pb["severity"], 0, now),
        )
    con.commit()
    log.info("quality checks: %s problems, %s invalid prices", len(problems), int((~df["is_valid_price"]).sum()))
    return df, problems


def monthly_table(con, df: pd.DataFrame) -> pd.DataFrame:
    d = df.copy()
    d["year"] = d["obs_date"].dt.year
    d["month"] = d["obs_date"].dt.month
    g = d.groupby(["year", "month"])["price_40kg"].agg(["mean", "median", "min", "max", "count"]).reset_index()
    con.execute("DELETE FROM monthly_observations WHERE market_id=? AND commodity_id=?", (TARGET_MARKET_ID, COMMODITY_ID))
    now = pkt_now_iso()
    for _, r in g.iterrows():
        con.execute(
            """INSERT INTO monthly_observations (year, month, market_id, commodity_id, mean_40kg, median_40kg,
               min_40kg, max_40kg, n_observations, source_key, created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
            (int(r["year"]), int(r["month"]), TARGET_MARKET_ID, COMMODITY_ID, round(float(r["mean"]), 2),
             round(float(r["median"]), 2), round(float(r["min"]), 2), round(float(r["max"]), 2), int(r["count"]),
             "amis_punjab_web+agribazaar_web", now),
        )
    con.commit()
    return g


def build_calendar_series(valid: pd.DataFrame) -> pd.DataFrame:
    """Calendar-indexed series. Observed rows carry genuine prices; other days are NaN in price_observed.
    price_cf is a carry-forward helper used ONLY for features, never as a training target."""
    start = valid["obs_date"].min()
    end = valid["obs_date"].max()
    cal = pd.DataFrame({"date": pd.date_range(start, end, freq="D")})
    obs = valid[["obs_date", "price_40kg", "min_40kg", "max_40kg", "quantity"]].rename(columns={"obs_date": "date"})
    cal = cal.merge(obs, on="date", how="left")
    cal["observed"] = cal["price_40kg"].notna()
    cal["price_cf"] = cal["price_40kg"].ffill()
    cal["quantity_cf"] = cal["quantity"].ffill()
    return cal


def observation_split(valid: pd.DataFrame, n_test: int = 15, n_valid: int = 12) -> dict:
    """Chronological split on verified observation dates, segment aware.

    AMIS Layyah wheat is reported in dense blocks separated by long gaps.
    A dense block is a run of observations with gaps of 45 days or less and at
    least 8 quotes. The held-out test set uses the last labelled part of the
    most recent dense block that is old enough to have real 30-day outcomes.
    The validation set uses the last observations of the previous dense block
    (or the same block before the test rows). Earlier observations form the
    training set. Newer blocks (for example the latest market quotes) stay out
    of evaluation and are used by the live forecasting engine and the final
    production refit. Time order is strict and nothing is shuffled.
    """
    v = valid.sort_values("obs_date").reset_index(drop=True)
    d = v.copy()
    d["segment_id"] = (d["obs_date"].diff().dt.days.fillna(0) > 45).cumsum()
    segs = [g for _, g in d.groupby("segment_id") if len(g) >= 8]
    if not segs:
        raise SystemExit("No dense enough reporting segments for a chronological split.")

    def _labelled_pool(g: pd.DataFrame) -> pd.DataFrame:
        # rows whose 30-day window has already passed inside this block
        return g[g["obs_date"] <= g["obs_date"].max() - pd.Timedelta(days=30)]

    test = None
    seg_index = None
    for idx in range(len(segs) - 1, -1, -1):
        pool = _labelled_pool(segs[idx])
        if len(pool) >= 5:
            test = pool.tail(n_test).copy()
            seg_index = idx
            break
    if test is None or len(test) < 3:
        raise SystemExit("Not enough labelled observations for a test split.")

    seg_before = d[d["obs_date"] < test["obs_date"].min()]
    earlier_segs = [g for _, g in seg_before.groupby("segment_id") if len(g) >= 8]
    if earlier_segs:
        val = earlier_segs[-1].tail(n_valid).copy()
    else:
        val = seg_before.tail(n_valid).copy()
    train = d[d["obs_date"] < val["obs_date"].min()].copy()
    if len(test) < 3 or len(val) < 3 or len(train) < 20:
        raise SystemExit(f"Not enough observations for a 3-way chronological split (train={len(train)}, validation={len(val)}, test={len(test)}).")
    latest = d.iloc[-1]
    meta = {
        "data_start": str(v["obs_date"].min().date()), "data_end": str(v["obs_date"].max().date()),
        "latest_observation_date": str(v["obs_date"].max().date()),
        "train": {"start": str(train["obs_date"].min().date()), "end": str(train["obs_date"].max().date()),
                  "calendar_days": int((train["obs_date"].max() - train["obs_date"].min()).days + 1), "observed": int(len(train))},
        "validation": {"start": str(val["obs_date"].min().date()), "end": str(val["obs_date"].max().date()),
                       "calendar_days": int((val["obs_date"].max() - val["obs_date"].min()).days + 1), "observed": int(len(val))},
        "test": {"start": str(test["obs_date"].min().date()), "end": str(test["obs_date"].max().date()),
                 "calendar_days": int((test["obs_date"].max() - test["obs_date"].min()).days + 1), "observed": int(len(test))},
        "split_rule": "segment-aware chronological split: test = last labelled part of the most recent dense reporting block with 30-day outcomes, validation = last observations of the previous dense block, train = all earlier observations. Newer blocks stay for live forecasting and production refit. No random split, no shuffle.",
        "test_label_cutoff": str((test["obs_date"].max()).date()),
        "note": "Rows after the test label cutoff are used by the live forecasting engine and the final production model refit, not by test evaluation.",
        "latest_observation_date_used_for_live_forecast": str(latest["obs_date"].date()),
    }
    cols = ["obs_date", "price_40kg", "min_40kg", "max_40kg", "quantity", "source_key", "verification_status"]
    return {"train": train[cols], "validation": val[cols], "test": test[cols], "metadata": meta}


def coverage_report(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    d = df.copy()
    d["year"] = d["obs_date"].dt.year
    d["month"] = d["obs_date"].dt.month
    cal_start = df["obs_date"].min().normalize()
    today = df["obs_date"].max().normalize()
    total_days = (today - cal_start).days + 1
    year_rows = []
    for y in range(cal_start.year, today.year + 1):
        ys = max(cal_start, pd.Timestamp(year=y, month=1, day=1))
        ye = min(today, pd.Timestamp(year=y, month=12, day=31))
        days = (ye - ys).days + 1
        n = int((d["year"] == y).sum())
        year_rows.append({"year": y, "calendar_days": days, "observations": n,
                          "coverage_pct": round(100.0 * n / days, 2) if days else 0.0})
    years = pd.DataFrame(year_rows)
    monthly = []
    for y in range(cal_start.year, today.year + 1):
        for m in range(1, 13):
            ms = pd.Timestamp(year=y, month=m, day=1)
            me = ms + pd.offsets.MonthEnd(0)
            if me < cal_start or ms > today:
                continue
            days = (min(me, today) - max(ms, cal_start)).days + 1
            n = int(((d["year"] == y) & (d["month"] == m)).sum())
            monthly.append({"year": y, "month": m, "calendar_days": days, "observations": n})
    monthly_df = pd.DataFrame(monthly)
    gaps = df["obs_date"].diff().dt.days.dropna()
    summary = {
        "search_start_required": "2001-01-01",
        "first_genuine_observation": str(df["obs_date"].min().date()),
        "latest_genuine_observation": str(df["obs_date"].max().date()),
        "total_calendar_days_since_first_obs": total_days,
        "total_observations": int(len(df)),
        "coverage_pct_since_first_obs": round(100.0 * len(df) / total_days, 2),
        "duplicate_dates": int(df["obs_date"].duplicated().sum()),
        "longest_gap_days": int(gaps.max()) if len(gaps) else 0,
        "mean_gap_days": round(float(gaps.mean()), 2) if len(gaps) else 0,
        "median_gap_days": float(gaps.median()) if len(gaps) else 0,
        "earliest_available_reason": "AMIS online daily archive for Layyah starts 2007-05-09; earlier AMIS historical report (1991-2007) covers only 5 major cities and excludes Layyah",
    }
    return years, {"summary": summary, "yearwise": year_rows, "monthly": monthly}


def contiguous_checked_window(con, market_id: int = TARGET_MARKET_ID) -> tuple[str | None, str | None]:
    """Return the largest contiguous block of checked calendar dates that ends at the latest checked date."""
    rows = [r[0] for r in con.execute(
        "SELECT obs_date FROM amis_dates_checked WHERE source_key='amis_punjab_web' AND market_id=? ORDER BY obs_date", (market_id,))]
    if not rows:
        return None, None
    checked = set(rows)
    end = date.fromisoformat(rows[-1])
    start = end
    while (start - timedelta(days=1)).isoformat() in checked:
        start -= timedelta(days=1)
    return start.isoformat(), end.isoformat()


def run_preprocessing(log=None) -> dict:
    log = log or setup_logger("preprocess", "pipeline.log")
    con = db.init_db()
    METADATA.mkdir(parents=True, exist_ok=True)
    PROCESSED.mkdir(parents=True, exist_ok=True)

    raw_all = load_observations(con)
    if raw_all.empty:
        raise SystemExit("No verified observations found. Run data collection first.")
    df, problems = quality_checks(con, raw_all, log)
    valid = df[df["is_valid_price"]].copy().sort_values("obs_date").reset_index(drop=True)
    # keep DB verification status in sync with the current quality rules, so the
    # forecasting engine never uses a quarantined quote as the "latest actual".
    for _, rrow in df.iterrows():
        status = "verified_single_source" if bool(rrow["is_valid_price"]) else "flagged_outlier"
        con.execute(
            """UPDATE daily_observations SET verification_status=?
               WHERE obs_date=? AND market_id=? AND commodity_id=?
                 AND verification_status IN ('verified_single_source','flagged_outlier','unverified','pending')""",
            (status, rrow["obs_date"].date().isoformat(), TARGET_MARKET_ID, COMMODITY_ID),
        )
    con.commit()

    processed_path = PROCESSED / "layyah_wheat_daily_processed.csv"
    df.to_csv(processed_path, index=False)
    valid.to_csv(PROCESSED / "layyah_wheat_daily_valid.csv", index=False)

    months = monthly_table(con, valid)
    months.to_csv(PROCESSED / "layyah_wheat_monthly.csv", index=False)

    years, coverage = coverage_report(valid)
    years.to_csv(REPORTS / "Data" / "coverage_yearwise.csv", index=False)
    pd.DataFrame(coverage["monthly"]).to_csv(REPORTS / "Data" / "coverage_monthly.csv", index=False)
    write_json(REPORTS / "Data" / "coverage_summary.json", coverage["summary"])
    write_json(REPORTS / "Data" / "quality_problems.json", {"count": len(problems), "problems": problems})
    if problems:
        pd.DataFrame(problems).to_csv(REPORTS / "Data" / "quality_problems.csv", index=False)
    else:
        (REPORTS / "Data" / "quality_problems.csv").write_text("obs_date,problem_type,description,severity" + chr(10), encoding="utf-8")

    splits = observation_split(valid)
    for name, path in (("train", DATASET_TRAIN), ("validation", DATASET_VALID), ("test", DATASET_TEST)):
        path.mkdir(parents=True, exist_ok=True)
        splits[name].to_csv(path / f"layyah_wheat_{name}.csv", index=False)
    write_json(METADATA / "split_metadata.json", splits["metadata"])
    write_json(METADATA / "preprocessing_metadata.json", {
        "generated_at": pkt_now_iso(), "target_market": TARGET_MARKET, "target_market_id": TARGET_MARKET_ID,
        "commodity": "Wheat", "commodity_id": COMMODITY_ID, "unit": "PKR per 40 kg",
        "conversion": "PKR per 40 kg = PKR per 100 kg * 0.4",
        "raw_observations": int(len(raw_all)), "valid_observations": int(len(valid)),
        "flagged_observations": int((~df["is_valid_price"]).sum()),
        "usable_for_training": bool(len(valid) >= MIN_OBSERVATIONS_FOR_TRAINING),
        "min_required_observations": MIN_OBSERVATIONS_FOR_TRAINING,
        "first_valid": str(valid["obs_date"].min().date()), "latest_valid": str(valid["obs_date"].max().date()),
        "note": "Prices come from the official AMIS Punjab daily list (2007-2026) and newer public Layyah quotes from AgriBazaar (December 2026) where AMIS has not published. All genuine verified observations are used; reporting segments are defined in feature engineering.",
    })
    con.close()
    log.info("preprocessing done: raw=%s valid=%s range=%s..%s", len(raw_all), len(valid),
             valid["obs_date"].min().date(), valid["obs_date"].max().date())
    return {"raw": int(len(raw_all)), "valid": int(len(valid)), "flagged": int((~df["is_valid_price"]).sum()),
            "first": str(valid["obs_date"].min().date()), "latest": str(valid["obs_date"].max().date())}


if __name__ == "__main__":
    print(run_preprocessing())
