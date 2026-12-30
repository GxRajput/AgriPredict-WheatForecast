"""Automatic daily update: collect -> validate -> refresh features -> forecast ->
reconcile -> monitor -> conditional retrain (champion / challenger) -> rollback.

This is the script that a Windows Task Scheduler job or cron job calls daily.
It never fabricates actual prices. If no new quote exists, the last verified
price keeps its original date and the forecast carries a freshness warning.

Run:
    .venv/Scripts/python.exe Machine_Learning/Automation/daily_update.py
    .venv/Scripts/python.exe Machine_Learning/Automation/daily_update.py --skip-collect
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from Shared import db
from Shared.config import MODELS, PRODUCTION, REPORTS
from Shared.utils import pkt_now, pkt_now_iso, setup_logger, write_json
from Machine_Learning.Data_Collection.Web_Collectors.amis_collector import AmisCollector
from Machine_Learning.Data_Collection.Web_Collectors.agribazaar_collector import collect_latest as collect_agribazaar
from Machine_Learning.Preprocessing.preprocess import run_preprocessing
from Machine_Learning.Feature_Engineering.build_features import build_feature_dataset
from Machine_Learning.Inference.predict import generate_forecast, ForecastError
from Machine_Learning.Monitoring.monitor import run_monitor
from Machine_Learning.Explainable_AI.explain import run_explanation

LOG = setup_logger("daily_update", "automation.log")


def _log_automation(job: str, status: str, details: dict) -> None:
    con = db.init_db()
    con.execute("INSERT INTO automation_history (run_at, job, status, details_json) VALUES (?,?,?,?)",
                (pkt_now_iso(), job, status, json.dumps(details, default=str)))
    con.commit(); con.close()


def collect_latest(lookback_days: int = 7, log=LOG) -> dict:
    con = db.init_db()
    end = date.today()
    start = end - timedelta(days=lookback_days)
    # clear checkpoints for the lookback window so each day is re-checked for new quotes
    con.execute("DELETE FROM amis_dates_checked WHERE source_key='amis_punjab_web' AND market_id=16 AND obs_date >= ?", (start.isoformat(),))
    con.commit()
    amis = {"status": "error", "added": 0}
    try:
        collector = AmisCollector(con, market_id=16, delay=0.5, logger=log)
        amis = collector.collect(start, end)
    except Exception as e:  # AMIS may be slow or down; other sources still run
        log.warning("AMIS collection failed: %s", e)
        amis = {"status": "error", "message": str(e)}
    agri = {"status": "error", "added": 0}
    try:
        agri = collect_agribazaar(con=con, logger=log)
    except Exception as e:
        log.warning("AgriBazaar collection failed: %s", e)
        agri = {"status": "error", "message": str(e)}
    con.close()
    return {"amis": amis, "agribazaar": agri}


def archive_production(tag: str) -> Path:
    dest = MODELS / "Archived" / tag
    dest.mkdir(parents=True, exist_ok=True)
    for f in PRODUCTION.glob("*"):
        if f.is_file():
            shutil.copy2(f, dest / f.name)
    return dest


def rollback(version_tag: str, log=LOG) -> dict:
    """Restore an archived production model set."""
    src = MODELS / "Archived" / version_tag
    if not src.exists():
        # allow partial name match
        matches = [p for p in (MODELS / "Archived").glob(f"*{version_tag}*") if p.is_dir()] if (MODELS / "Archived").exists() else []
        if not matches:
            return {"status": "ROLLBACK_FAILED", "message": f"No archived model found for '{version_tag}'"}
        src = matches[0]
    PRODUCTION.mkdir(parents=True, exist_ok=True)
    for f in src.glob("*"):
        if f.is_file():
            shutil.copy2(f, PRODUCTION / f.name)
    con = db.init_db()
    con.execute("INSERT INTO retraining_history (run_at, trigger, old_version, new_version, decision, details_json) VALUES (?,?,?,?,?,?)",
                (pkt_now_iso(), "manual_rollback", None, version_tag, "rolled_back", json.dumps({"source": str(src)})))
    con.commit(); con.close()
    log.info("rolled back production models to %s", src)
    return {"status": "ROLLED_BACK", "restored_from": str(src)}


def conditional_retrain(monitor_result: dict, force: bool = False, log=LOG) -> dict:
    """Train challenger, compare with champion on validation MAE, promote only if better."""
    decision = monitor_result["retrain_decision"]
    if not (decision["should_retrain"] or force):
        return {"status": "SKIPPED", "reason": "no retraining trigger", "details": decision}
    old_cfg = json.loads((PRODUCTION / "active_model.json").read_text(encoding="utf-8")) if (PRODUCTION / "active_model.json").exists() else {}
    tag = f"{old_cfg.get('version', 'v0')}_{pkt_now().strftime('%Y%m%d_%H%M%S')}"
    archive_production(tag)
    challenger = run_training_challenger()
    promoted = False
    details = {}
    if old_cfg and challenger.get("status") == "TRAINED":
        old_val = {"h7": (old_cfg.get("model_7") or {}).get("cv_MAE") or (old_cfg.get("model_7") or {}).get("validation_MAE"),
                   "h30": (old_cfg.get("model_30") or {}).get("cv_MAE") or (old_cfg.get("model_30") or {}).get("validation_MAE")}
        new_val = challenger.get("validation_MAE") or {}
        better = []
        for h in ("h7", "h30"):
            o, n = old_val.get(h), new_val.get(h)
            if o is None or n is None or n <= o:
                better.append(h)
        if better:
            promoted = True
        else:
            rollback(tag, log)
        details = {"old": old_val, "new": new_val, "better_horizons": better, "promoted": promoted}
    elif challenger.get("status") == "TRAINED":
        promoted = True
        details = {"promoted": True, "note": "no previous active model"}
    con = db.init_db()
    con.execute("INSERT INTO retraining_history (run_at, trigger, old_version, new_version, decision, details_json) VALUES (?,?,?,?,?,?)",
                (pkt_now_iso(), "; ".join(decision.get("reasons", [])) or "forced", old_cfg.get("version"),
                 challenger.get("version"), "promoted" if promoted else "champion_kept", json.dumps(details, default=str)))
    con.commit(); con.close()
    log.info("conditional retrain: promoted=%s", promoted)
    return {"status": "TRAINED", "promoted": promoted, "details": details, "archive_tag": tag}


def run_training_challenger() -> dict:
    from Machine_Learning.Training.train import run_training
    try:
        res = run_training()
        cfg = json.loads((PRODUCTION / "active_model.json").read_text(encoding="utf-8"))
        val_mae = {h: (cfg["model_7" if h == "h7" else "model_30"].get("cv_MAE") or cfg["model_7" if h == "h7" else "model_30"].get("validation_MAE"))
                   for h in ("h7", "h30")}
        return {"status": "TRAINED", "version": cfg["version"], "validation_MAE": val_mae, "test_metrics": res.get("test_metrics")}
    except Exception as e:
        return {"status": "TRAINING_FAILED", "error": str(e)}


def _latest_snapshot() -> tuple[str | None, int]:
    con = db.connect()
    try:
        row = con.execute("SELECT MAX(obs_date) FROM daily_observations WHERE market_id=16 AND commodity_id=1 AND verification_status NOT LIKE 'flagged%'").fetchone()
        n = con.execute("SELECT COUNT(*) FROM daily_observations WHERE market_id=16 AND commodity_id=1 AND verification_status NOT LIKE 'flagged%'").fetchone()[0]
    finally:
        con.close()
    return (row[0] if row else None), int(n)


def run_daily_update(skip_collect: bool = False, force_retrain: bool = False, lookback_days: int = 7) -> dict:
    result = {"started_at": pkt_now_iso(), "steps": {}}
    try:
        before_date, before_n = _latest_snapshot()
        if skip_collect:
            result["steps"]["collection"] = {"status": "SKIPPED"}
        else:
            result["steps"]["collection"] = collect_latest(lookback_days)
        result["steps"]["preprocessing"] = run_preprocessing()
        result["steps"]["features"] = {"rows": build_feature_dataset()["rows"]}
        after_date, after_n = _latest_snapshot()
        new_data = (after_date != before_date) or (after_n > before_n)
        result["new_data"] = {"new_data_found": bool(new_data), "latest_before": before_date, "latest_after": after_date,
                               "valid_count_before": before_n, "valid_count_after": after_n}
        forecasts = {}
        for h in (7, 30):
            try:
                f = generate_forecast(h, save=True)
                forecasts[h] = {"status": f["status"], "trend": f["trend"], "latest_actual_date": f["latest_actual_price_date"],
                                "first_forecast_date": f["forecast"][0]["forecast_date"], "last_forecast_date": f["forecast"][-1]["forecast_date"]}
            except ForecastError as e:
                forecasts[h] = {"status": e.code, "message": e.message}
        result["steps"]["forecasts"] = forecasts
        monitor_result = run_monitor()
        result["steps"]["monitor"] = {"n_evaluated": monitor_result["forecast_error_metrics"].get("n_evaluated"),
                                      "retrain_trigger": monitor_result["retrain_decision"]["should_retrain"]}
        # Learn from every new price as soon as it arrives.
        result["steps"]["retrain"] = conditional_retrain(monitor_result, force=force_retrain or bool(new_data))
        # Forecasts use the refreshed model and latest price.
        try:
            for h in (7, 30):
                f = generate_forecast(h, save=True)
                result["steps"]["forecasts"][h] = {"status": f["status"], "trend": f["trend"],
                                                    "latest_actual_date": f["latest_actual_price_date"],
                                                    "first_forecast_date": f["forecast"][0]["forecast_date"],
                                                    "last_forecast_date": f["forecast"][-1]["forecast_date"]}
        except Exception as e:
            log.warning("forecast refresh after training failed: %s", e)
        try:
            run_explanation()
            result["steps"]["explanation"] = {"status": "updated"}
        except Exception as e:
            result["steps"]["explanation"] = {"status": "error", "message": str(e)}
        result["status"] = "completed"
    except Exception as e:
        result["status"] = "failed"
        result["error"] = str(e)
        LOG.exception("daily update failed: %s", e)
    result["finished_at"] = pkt_now_iso()
    _log_automation("daily_update", result["status"], result)
    write_json(REPORTS / "Development" / "last_daily_update.json", result)
    return result


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-collect", action="store_true")
    ap.add_argument("--force-retrain", action="store_true")
    ap.add_argument("--lookback-days", type=int, default=7)
    args = ap.parse_args()
    print(json.dumps(run_daily_update(args.skip_collect, args.force_retrain, args.lookback_days), indent=2, default=str))
