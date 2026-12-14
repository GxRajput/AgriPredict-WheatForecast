"""Monitoring: reconcile forecasts with actual observations, error metrics, drift.

- Matches saved forecast values with newly arrived genuine observations.
- Computes rolling forecast error metrics (MAE, MAPE, bias).
- Computes simple price drift indicators and data freshness.
- Decides whether retraining is justified.

Run:
    .venv/Scripts/python.exe Machine_Learning/Monitoring/monitor.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from Shared import db
from Shared.config import PRODUCTION, REPORTS
from Shared.utils import pkt_now, pkt_now_iso, setup_logger, write_json

TARGET_MARKET_ID = 16
COMMODITY_ID = 1


def evaluate_actuals(log=None) -> dict:
    """Compare past forecasts with real observations. Never fabricates actuals."""
    log = log or setup_logger("monitor", "monitor.log")
    con = db.init_db()
    rows = con.execute(
        """SELECT fv.id AS fv_id, fv.target_date, fv.predicted_price, fr.horizon, fr.run_at, fr.model_version,
                  (SELECT d.obs_date FROM daily_observations d
                   WHERE d.market_id=? AND d.commodity_id=? AND d.verification_status NOT LIKE 'flagged%'
                     AND d.obs_date <= fv.target_date
                   ORDER BY d.obs_date DESC LIMIT 1) AS actual_date,
                  (SELECT d.price_40kg FROM daily_observations d
                   WHERE d.market_id=? AND d.commodity_id=? AND d.verification_status NOT LIKE 'flagged%'
                     AND d.obs_date <= fv.target_date
                   ORDER BY d.obs_date DESC LIMIT 1) AS actual_price
           FROM forecast_values fv JOIN forecast_runs fr ON fr.id = fv.run_id
           WHERE fv.id NOT IN (SELECT forecast_value_id FROM actual_vs_predicted)
           ORDER BY fv.target_date""",
        (TARGET_MARKET_ID, COMMODITY_ID, TARGET_MARKET_ID, COMMODITY_ID),
    ).fetchall()
    matched = 0
    for r in rows:
        if r["actual_price"] is None or r["actual_date"] is None:
            continue
        # Only evaluate when the observation is not older than the forecast origin (real new information)
        if r["actual_date"] <= (r["run_at"] or "")[:10]:
            continue
        actual = float(r["actual_price"])
        pred = float(r["predicted_price"] or 0)
        err = pred - actual
        con.execute(
            "INSERT OR IGNORE INTO actual_vs_predicted (forecast_value_id, target_date, actual_price, abs_error, pct_error, evaluated_at) VALUES (?,?,?,?,?,?)",
            (r["fv_id"], r["target_date"], actual, abs(err), (abs(err) / actual * 100.0) if actual else None, pkt_now_iso()),
        )
        matched += 1
    con.commit()
    if matched:
        log.info("monitor: %s forecast values matched with genuine actuals", matched)
    con.close()
    return {"matched": matched}


def compute_metrics() -> dict:
    con = db_init = db.init_db()
    df = db.query_df(
        """SELECT fr.horizon, avp.target_date, avp.actual_price, fv.predicted_price, avp.abs_error, avp.pct_error
           FROM actual_vs_predicted avp
           JOIN forecast_values fv ON fv.id = avp.forecast_value_id
           JOIN forecast_runs fr ON fr.id = fv.run_id
           ORDER BY avp.target_date"""
    )
    con.close()
    out = {"n_evaluated": int(len(df)), "by_horizon": {}}
    if df.empty:
        return out
    for h, g in df.groupby("horizon"):
        out["by_horizon"][str(int(h))] = {
            "n": int(len(g)),
            "MAE": round(float(g["abs_error"].mean()), 3),
            "MAPE_pct": round(float(g["pct_error"].dropna().mean()), 3) if g["pct_error"].notna().any() else None,
            "bias": round(float((g["predicted_price"] - g["actual_price"]).mean()), 3),
        }
    return out


def drift_analysis() -> dict:
    try:
        cfg = json.loads((PRODUCTION / "production_config.json").read_text(encoding="utf-8"))
        val_mae = {h: cfg["winners"][h]["validation_MAE"] for h in ("h7", "h30")}
    except Exception:
        val_mae = {}
    df = db.query_df(
        """SELECT obs_date, price_40kg FROM daily_observations
           WHERE market_id=? AND commodity_id=? AND verification_status NOT LIKE 'flagged%' ORDER BY obs_date""",
        (TARGET_MARKET_ID, COMMODITY_ID),
    )
    if df.empty:
        return {"status": "no_data"}
    latest = df["obs_date"].iloc[-1]
    recent = df.tail(30)["price_40kg"].astype(float)
    older = df[df["obs_date"] < str(pd.to_datetime(latest) - pd.Timedelta(days=365))]["price_40kg"].astype(float)
    z = None
    if len(older) > 30 and older.std() > 0:
        z = float((recent.mean() - older.mean()) / older.std())
    days_since = (pkt_now().date() - pd.Timestamp(latest).date()).days
    return {
        "latest_observation": str(latest), "days_since_latest_observation": int(days_since),
        "recent_30_obs_mean": round(float(recent.mean()), 2),
        "older_mean": round(float(older.mean()), 2) if len(older) else None,
        "level_shift_z_score": round(z, 3) if z is not None else None,
        "validation_MAE_reference": val_mae,
        "observations_total": int(len(df)),
    }


def retrain_decision(metrics: dict, drift: dict, days_since_training: float | None) -> dict:
    reasons = []
    # 1. New data volume
    try:
        cfg = json.loads((PRODUCTION / "active_model.json").read_text(encoding="utf-8"))
        last_train = cfg.get("trained_at", "")
    except Exception:
        last_train = ""
    con = db.connect()
    new_obs = con.execute(
        "SELECT COUNT(*) FROM daily_observations WHERE market_id=? AND commodity_id=? AND obs_date > ? AND verification_status NOT LIKE 'flagged%'",
        (TARGET_MARKET_ID, COMMODITY_ID, (last_train or "1900-01-01")[:10]),
    ).fetchone()[0]
    con.close()
    if new_obs >= 30:
        reasons.append(f"{new_obs} new verified observations since last training")
    if days_since_training is not None and days_since_training > 90:
        reasons.append(f"{int(days_since_training)} days since last training")
    ref = drift.get("validation_MAE_reference") or {}
    for h, m in (metrics.get("by_horizon") or {}).items():
        key = f"h{h}"
        if key in ref and m.get("MAE") is not None and ref[key]:
            if m["MAE"] > 1.5 * float(ref[key]) and m.get("n", 0) >= 5:
                reasons.append(f"rolling MAE for horizon {h} ({m['MAE']}) > 1.5 x validation MAE ({ref[key]})")
    if drift.get("level_shift_z_score") is not None and abs(drift["level_shift_z_score"]) > 2.5:
        reasons.append(f"price level shift z-score {drift['level_shift_z_score']}")
    return {"should_retrain": bool(reasons), "reasons": reasons, "new_observations_since_training": int(new_obs)}


def run_monitor(log=None) -> dict:
    log = log or setup_logger("monitor", "monitor.log")
    rec = evaluate_actuals(log)
    metrics = compute_metrics()
    drift = drift_analysis()
    decision = retrain_decision(metrics, drift, None)
    result = {
        "generated_at": pkt_now_iso(),
        "reconciliation": rec,
        "forecast_error_metrics": metrics,
        "drift": drift,
        "retrain_decision": decision,
        "data_quality_problems": int(db.query_df("SELECT COUNT(*) AS n FROM data_quality_problems")["n"].iloc[0]),
    }
    write_json(REPORTS / "Models" / "monitoring_latest.json", result)
    log.info("monitor: evaluated=%s retrain=%s", metrics.get("n_evaluated"), decision["should_retrain"])
    return result


if __name__ == "__main__":
    print(json.dumps(run_monitor(), indent=2, default=str))
