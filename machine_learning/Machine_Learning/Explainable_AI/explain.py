"""Plain-language key factors for the current forecast (concise, no jargon)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from Shared.config import PROCESSED, PRODUCTION, REPORTS
from Shared.modeling import artifactable_path, feature_columns, load_artifact, make_X, predict_ratio_batch
from Shared.utils import pkt_now_iso, setup_logger, write_json

FACTOR_LABELS = {
    "obs_lag_1": "Latest quote change", "obs_lag_2": "Previous quote change", "obs_lag_3": "Change 3 quotes ago",
    "obs_lag_4": "Change 4 quotes ago", "obs_lag_5": "Change 5 quotes ago",
    "roll_ret_mean_3": "Average recent change", "roll_ret_std_3": "Recent price volatility",
    "roll_ret_mean_5": "Average recent change", "roll_ret_std_5": "Recent price volatility",
    "roll_ret_std_10": "Recent price volatility", "price_vs_mean_5": "Price vs recent average",
    "price_vs_mean_10": "Price vs recent average", "high_5": "Near recent high",
    "low_5": "Near recent low", "momentum_5": "Price momentum (last 5 quotes)",
    "momentum_10": "Price momentum (last 10 quotes)", "range_pct_5": "Recent price range",
    "month_sin": "Season (time of year)", "month_cos": "Season (time of year)", "doy_sin": "Season (time of year)",
    "doy_cos": "Season (time of year)", "quarter": "Quarter of year", "is_rabi_sowing": "Wheat sowing season",
    "is_rabi_harvest": "Wheat harvest season", "days_since_prev_obs": "Gap since last quote",
    "last_quantity": "Market arrivals",
}


def factor_label(feature: str) -> str:
    return FACTOR_LABELS.get(feature, feature.replace("_", " ").capitalize())


def key_factors_for(cfg: dict, feat_row: pd.DataFrame, horizon: int, top_n: int = 3) -> list[dict]:
    """One-at-a-time sensitivity: how much the forecast changes if a feature is at its usual level."""
    key = "model_7" if horizon == 7 else "model_30"
    hkey = "h7" if horizon == 7 else "h30"
    info = cfg.get(key) or {}
    if info.get("model") in ("naive_last_price", "median_ratio") or not info.get("artifact"):
        return []
    try:
        model = load_artifact(artifactable_path(info["artifact"]))
        cols = feature_columns()
        X = make_X(feat_row)
        price = float(feat_row["price_40kg"].iloc[0])
        base = float(np.clip(predict_ratio_batch(model, X)[0], *(info.get("ratio_bounds") or [0.5, 2.0])))
        medians = cfg.get("feature_medians") or {}
        top_features = (cfg.get("top_features") or {}).get(hkey) or []
        out = []
        seen = set()
        for f in top_features:
            if f not in cols:
                continue
            label = factor_label(f)
            if label in seen:
                continue
            seen.add(label)
            if f not in medians or pd.isna(X[f].iloc[0]):
                continue
            X2 = X.copy()
            X2[f] = float(medians[f])
            alt = float(np.clip(predict_ratio_batch(model, X2)[0], *(info.get("ratio_bounds") or [0.5, 2.0])))
            effect = (base - alt) * price
            if abs(effect) < 1:
                continue
            out.append({"factor": label, "effect_pkr": round(effect, 0), "direction": "up" if effect > 0 else "down"})
        out.sort(key=lambda d: -abs(d["effect_pkr"]))
        return out[:top_n]
    except Exception:
        return []


def run_explanation() -> dict:
    log = setup_logger("explain", "pipeline.log")
    cfg = json.loads((PRODUCTION / "active_model.json").read_text(encoding="utf-8"))
    feats = pd.read_csv(PROCESSED / "layyah_wheat_features.csv", parse_dates=["obs_date"])
    latest_row = feats.sort_values("obs_date").tail(1).copy()
    out = {
        "generated_at": pkt_now_iso(),
        "latest_observation_date": str(latest_row["obs_date"].iloc[0].date()),
        "latest_price_40kg": float(latest_row["price_40kg"].iloc[0]),
        "models": {},
    }
    for hname, h in (("h7", 7), ("h30", 30)):
        key = "model_7" if h == 7 else "model_30"
        out["models"][hname] = {
            "selected_model": cfg[key]["model"],
            "selected_label": cfg[key].get("label", cfg[key]["model"]),
            "validation_MAE": cfg[key].get("validation_MAE"),
            "key_factors": key_factors_for(cfg, latest_row, h),
        }
    write_json(REPORTS / "Models" / "explanation_latest.json", out)
    log.info("key factors written for %s", out["latest_observation_date"])
    return out


if __name__ == "__main__":
    print(json.dumps(run_explanation(), indent=2, default=str))
