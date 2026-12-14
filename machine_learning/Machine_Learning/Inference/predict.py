"""Forecasting engine for Layyah Mandi wheat (7-day and 30-day horizons).

Reads verified observations from SQLite, uses the latest engineered feature row,
loads the production model selected during training (ratio model), and returns a
structured forecast with uncertainty, key factors and freshness warnings.
Forecast dates always start after today (Pakistan time), never in the past.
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
from Shared.config import (FORECAST_DIR, HORIZONS, MIN_OBSERVATIONS_FOR_TRAINING, PROCESSED, PRODUCTION,
                           TARGET_CROP, TARGET_UNIT)
from Shared.modeling import clip_ratio, geometric_path, predict_ratio
from Shared.utils import pkt_now, pkt_now_iso, write_json
from Machine_Learning.Explainable_AI.explain import key_factors_for

TARGET_MARKET_ID = 16
COMMODITY_ID = 1
SOURCE_LABELS = {
    "amis_punjab_web": "AMIS Punjab (official)",
    "agribazaar_web": "AgriBazaar Pakistan (market page)",
}


def source_label(source_key: str | None) -> str:
    if not source_key:
        return "Official market source"
    return SOURCE_LABELS.get(source_key, source_key)


class ForecastError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def _active_config() -> dict:
    path = PRODUCTION / "active_model.json"
    if not path.exists():
        raise ForecastError("MODEL_NOT_AVAILABLE", "No production model found. Run training first.")
    return json.loads(path.read_text(encoding="utf-8"))


def _latest_actual() -> dict:
    con = db.connect()
    try:
        row = con.execute(
            """SELECT obs_date, price_40kg, source_key FROM daily_observations
               WHERE market_id=? AND commodity_id=? AND verification_status NOT LIKE 'flagged%'
               ORDER BY obs_date DESC LIMIT 1""",
            (TARGET_MARKET_ID, COMMODITY_ID)).fetchone()
        count = con.execute(
            """SELECT COUNT(*) FROM daily_observations
               WHERE market_id=? AND commodity_id=? AND verification_status NOT LIKE 'flagged%'""",
            (TARGET_MARKET_ID, COMMODITY_ID)).fetchone()[0]
    finally:
        con.close()
    if not row:
        raise ForecastError("INSUFFICIENT_VERIFIED_DATA", "No verified Layyah wheat observations found.")
    if count < MIN_OBSERVATIONS_FOR_TRAINING:
        raise ForecastError("INSUFFICIENT_VERIFIED_DATA", f"Only {count} verified observations available; at least {MIN_OBSERVATIONS_FOR_TRAINING} are required.")
    return {"date": row["obs_date"], "price_40kg": float(row["price_40kg"]), "source_key": row["source_key"], "count": int(count)}


def _load_features() -> pd.DataFrame:
    path = PROCESSED / "layyah_wheat_features.csv"
    if not path.exists():
        raise ForecastError("INSUFFICIENT_VERIFIED_DATA", "Feature dataset not found. Run preprocessing and feature engineering.")
    df = pd.read_csv(path, parse_dates=["obs_date"])
    if df.empty:
        raise ForecastError("INSUFFICIENT_VERIFIED_DATA", "Feature dataset is empty.")
    return df


def _direct_prediction(model_info: dict, row: pd.DataFrame) -> float:
    name = model_info["model"]
    if name != "naive_last_price" and not model_info.get("artifact"):
        raise ForecastError("MODEL_NOT_AVAILABLE", f"Artifact missing for model {name}.")
    ratio = predict_ratio(name, model_info.get("artifact"), row)
    if not np.isfinite(ratio) or ratio <= 0:
        raise ForecastError("MODEL_NOT_AVAILABLE", f"Model {name} returned an invalid ratio.")
    ratio = clip_ratio(ratio, model_info.get("ratio_bounds"))
    return float(row["price_40kg"].iloc[0]) * ratio


def generate_forecast(horizon: int, save: bool = True) -> dict:
    if horizon not in HORIZONS:
        raise ForecastError("UNSUPPORTED_HORIZON", "Only the 7-day and 30-day horizons are supported.")
    cfg = _active_config()
    latest = _latest_actual()
    feats = _load_features()
    row_df = feats[feats["obs_date"] == pd.Timestamp(latest["date"])]
    if row_df.empty:
        row_df = feats.sort_values("obs_date").tail(1)
    feature_row = row_df.iloc[[0]].copy()
    model_key = "model_7" if horizon == 7 else "model_30"
    model_info = cfg[model_key]

    p7 = _direct_prediction(cfg["model_7"], feature_row)
    p30 = _direct_prediction(cfg["model_30"], feature_row)
    p0 = float(feature_row["price_40kg"].iloc[0])
    path = geometric_path(p0, p7, p30)

    sigma7 = float(cfg["model_7"].get("sigma") or 1.0)
    sigma30 = float(cfg["model_30"].get("sigma") or 1.0)
    latest_date = pd.Timestamp(latest["date"]).date()
    today = pkt_now().date()
    # Forecast dates always run forward from today (never a past month).
    base_date = max(latest_date, today)
    days = []
    for _, r in path[path["lead_day"] <= horizon].iterrows():
        k = int(r["lead_day"])
        pred = float(r["predicted_price"])
        sigma = sigma7 if k <= 7 else sigma7 + (sigma30 - sigma7) * (k - 7) / 23.0
        lower = max(0.0, pred - 1.96 * sigma)
        upper = pred + 1.96 * sigma
        days.append({
            "lead_day": k, "forecast_date": (base_date + pd.Timedelta(days=k)).isoformat(),
            "predicted_price": round(pred, 2), "currency": "PKR", "unit": TARGET_UNIT,
            "expected_change": round(pred - p0, 2),
            "expected_change_pct": round(100.0 * (pred - p0) / p0, 2) if p0 else None,
            "lower_interval": round(lower, 2), "upper_interval": round(upper, 2),
        })
    endpoint = days[-1]
    prices = [d["predicted_price"] for d in days]
    change_pct = endpoint["expected_change_pct"]
    trend = "stable" if abs(change_pct or 0) < 0.5 else ("increasing" if change_pct > 0 else "decreasing")
    days_since = (today - latest_date).days
    warnings = []
    if days_since > 7:
        warnings.append({
            "code": "STALE_DATA",
            "message": f"Latest verified Layyah wheat price is from {latest['date']} ({days_since} days ago). The forecast starts from this latest verified price; verify the current market price before use.",
        })
    factors = key_factors_for(cfg, feature_row, horizon)
    result = {
        "status": "OK" if not warnings else "OK_WITH_WARNINGS",
        "target_crop": TARGET_CROP, "target_market": "Layyah Mandi", "district": "Layyah", "province": "Punjab", "country": "Pakistan",
        "currency": "PKR", "unit": TARGET_UNIT, "horizon_days": horizon, "generated_at": pkt_now_iso(),
        "latest_actual_price": round(latest["price_40kg"], 2), "latest_actual_price_date": latest["date"],
        "latest_actual_source": source_label(latest.get("source_key")),
        "forecast_start_date": days[0]["forecast_date"],
        "data_freshness_days": int(days_since), "model_version": cfg["version"],
        "model_used": model_info["model"], "model_used_label": model_info.get("label", model_info["model"]),
        "model_used_h7": cfg["model_7"]["model"], "model_used_h30": cfg["model_30"]["model"],
        "trend": trend,
        "key_factors": factors,
        "summary": {
            "min_predicted_price": round(min(prices), 2), "max_predicted_price": round(max(prices), 2),
            "average_predicted_price": round(float(np.mean(prices)), 2),
            "highest_forecast_date": max(days, key=lambda d: d["predicted_price"])["forecast_date"],
            "lowest_forecast_date": min(days, key=lambda d: d["predicted_price"])["forecast_date"],
            "expected_change_pkr": endpoint["expected_change"], "expected_change_pct": change_pct,
        },
        "uncertainty": {
            "method": "validation error (normal approximation, 95% interval)",
            "sigma_7day_pkr": round(sigma7, 2), "sigma_30day_pkr": round(sigma30, 2),
            "note": "Intervals widen with lead time. They do not include policy shocks, strikes or floods.",
        },
        "warnings": warnings, "forecast": days,
    }
    if save:
        _save_forecast(result)
    return result


def _save_forecast(result: dict) -> None:
    FORECAST_DIR.mkdir(parents=True, exist_ok=True)
    write_json(FORECAST_DIR / f"forecast_{result['horizon_days']}day_latest.json", result)
    con = db.init_db()
    try:
        cur = con.execute(
            "INSERT INTO forecast_runs (run_at, horizon, model_version, latest_actual_date, latest_actual_price, status, meta_json) VALUES (?,?,?,?,?,?,?)",
            (result["generated_at"], result["horizon_days"], result["model_version"], result["latest_actual_price_date"],
             result["latest_actual_price"], result["status"], json.dumps({"model_used": result["model_used"], "trend": result["trend"]})))
        run_id = cur.lastrowid
        for d in result["forecast"]:
            con.execute("INSERT INTO forecast_values (run_id, target_date, lead_day, predicted_price, lower_interval, upper_interval) VALUES (?,?,?,?,?,?)",
                        (run_id, d["forecast_date"], d["lead_day"], d["predicted_price"], d["lower_interval"], d["upper_interval"]))
        con.commit()
    finally:
        con.close()


def forecast_summary() -> dict:
    out = {}
    for h in HORIZONS:
        try:
            f = generate_forecast(h, save=False)
            out[f"forecast_{h}"] = {"status": f["status"], "trend": f["trend"], "summary": f["summary"],
                                    "latest_actual_price": f["latest_actual_price"], "latest_actual_price_date": f["latest_actual_price_date"],
                                    "model_used": f["model_used"], "warnings": f["warnings"]}
        except ForecastError as e:
            out[f"forecast_{h}"] = {"status": e.code, "message": e.message}
    return out


def engine_status() -> dict:
    status = {"database": "unknown", "observations": 0, "latest_actual": None, "model": None}
    try:
        con = db.connect()
        n = con.execute("SELECT COUNT(*) FROM daily_observations WHERE market_id=? AND commodity_id=? AND verification_status NOT LIKE 'flagged%'",
                        (TARGET_MARKET_ID, COMMODITY_ID)).fetchone()[0]
        row = con.execute("SELECT obs_date, price_40kg, source_key FROM daily_observations WHERE market_id=? AND commodity_id=? AND verification_status NOT LIKE 'flagged%' ORDER BY obs_date DESC LIMIT 1",
                          (TARGET_MARKET_ID, COMMODITY_ID)).fetchone()
        con.close()
        status["database"] = "ok"; status["observations"] = int(n)
        if row:
            status["latest_actual"] = {"date": row["obs_date"], "price_40kg": row["price_40kg"],
                                       "source": source_label(row["source_key"])}
    except Exception as e:
        status["database"] = f"error: {e}"
    try:
        cfg = _active_config()
        status["model"] = {"version": cfg["version"], "model_7": cfg["model_7"]["model"], "model_30": cfg["model_30"]["model"],
                           "label_7": cfg["model_7"].get("label", cfg["model_7"]["model"]),
                           "label_30": cfg["model_30"].get("label", cfg["model_30"]["model"]),
                           "trained_at": cfg.get("trained_at"), "trained_through": cfg.get("trained_through")}
    except ForecastError as e:
        status["model"] = {"status": e.code, "message": e.message}
    return status


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--horizon", type=int, default=7, choices=[7, 30])
    args = ap.parse_args()
    try:
        print(json.dumps(generate_forecast(args.horizon), indent=2, ensure_ascii=False))
    except ForecastError as e:
        print(json.dumps({"status": e.code, "message": e.message}, indent=2))
