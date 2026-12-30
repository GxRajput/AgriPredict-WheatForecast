"""Lightweight FastAPI prediction service for AgriPredict Wheat Forecast ML.

Endpoints:
  GET  /health
  GET  /api/v1/market/latest
  GET  /api/v1/market/history
  GET  /api/v1/forecast/7
  GET  /api/v1/forecast/30
  GET  /api/v1/forecast/summary
  GET  /api/v1/model/info
  GET  /api/v1/data/quality
  GET  /api/v1/system/status
  POST /api/v1/admin/collect     (X-Admin-Token)
  POST /api/v1/admin/retrain     (X-Admin-Token)
  POST /api/v1/admin/validate    (X-Admin-Token)
  POST /api/v1/admin/rollback    (X-Admin-Token)

Web GUI:
  GET  /                        (dashboard served from Prediction_Service/static)

Run:
  .venv/Scripts/python.exe -m uvicorn Prediction_Service.app:app --host 127.0.0.1 --port 8000
"""
from __future__ import annotations

import json
import os
import sys
import time
from datetime import date
from pathlib import Path
from typing import Optional

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from Shared import db
from Shared.config import ADMIN_TOKEN, API_HOST, API_PORT, METADATA, PRODUCTION, REPORTS, TARGET_CROP, TARGET_MARKET
from Shared.utils import pkt_now, pkt_now_iso
from Machine_Learning.Inference import predict as engine
from Machine_Learning.Inference.predict import ForecastError, engine_status

START_TIME = time.time()
_CACHE: dict[str, tuple[float, dict]] = {}
CACHE_TTL_SEC = 60
STATIC_DIR = Path(__file__).resolve().parent / "static"

app = FastAPI(
    title="AgriPredict Wheat Forecast ML API",
    description="Wheat wholesale price forecasting API for Layyah Mandi, District Layyah, Punjab, Pakistan. "
                "Only wheat and only Layyah Mandi are supported. Forecast horizons: next 7 and next 30 days.",
    docs_url=None, redoc_url=None, openapi_url=None,
)
_origins = [o.strip() for o in os.getenv("AGRIPREDICT_ALLOWED_ORIGINS", "").split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins or ["http://localhost:8081", "http://127.0.0.1:8081"],
    allow_credentials=False, allow_methods=["GET", "POST"], allow_headers=["Content-Type", "X-Admin-Token"],
)
if STATIC_DIR.is_dir():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/", include_in_schema=False)
def web_gui():
    """Serve the web GUI (single-page dashboard) from Prediction_Service/static."""
    index = STATIC_DIR / "index.html"
    if not index.exists():
        raise HTTPException(status_code=404, detail="Web GUI files not found.")
    return FileResponse(str(index), media_type="text/html; charset=utf-8")


@app.on_event("startup")
def _startup() -> None:
    try:
        db.init_db()
    except Exception:
        pass
    try:
        from Machine_Learning.Automation.auto_scheduler import start_auto_update
        start_auto_update()
    except Exception:
        pass


@app.exception_handler(ForecastError)
async def _forecast_error_handler(request: Request, exc: ForecastError):
    code = {"MODEL_NOT_AVAILABLE": 503, "INSUFFICIENT_VERIFIED_DATA": 503, "UNSUPPORTED_HORIZON": 400}.get(exc.code, 500)
    return JSONResponse(status_code=code, content={"status": exc.code, "message": exc.message})


def _check_scope(market: Optional[str], crop: Optional[str]) -> None:
    if market is not None and market.strip().lower() not in (TARGET_MARKET.lower(), "layyah mandi"):
        raise HTTPException(status_code=400, detail={"status": "UNSUPPORTED_MARKET", "message": "Only Layyah Mandi is supported."})
    if crop is not None and crop.strip().lower() != TARGET_CROP.lower():
        raise HTTPException(status_code=400, detail={"status": "UNSUPPORTED_CROP", "message": "Only Wheat is supported."})


def _require_admin(x_admin_token: Optional[str] = Header(default=None, alias="X-Admin-Token")) -> None:
    if not ADMIN_TOKEN:
        raise HTTPException(status_code=503, detail={"status": "ADMIN_NOT_CONFIGURED", "message": "Set AGRIPREDICT_ADMIN_TOKEN in .env to enable admin operations."})
    if not x_admin_token or x_admin_token != ADMIN_TOKEN:
        raise HTTPException(status_code=401, detail={"status": "UNAUTHORIZED", "message": "Valid X-Admin-Token header required."})


def _cached(key: str, builder):
    now = time.time()
    if key in _CACHE and now - _CACHE[key][0] < CACHE_TTL_SEC:
        return _CACHE[key][1]
    value = builder()
    _CACHE[key] = (now, value)
    return value


@app.get("/health")
def health():
    con = db.connect()
    try:
        con.execute("SELECT 1")
        db_state = "ok"
    except Exception as e:
        db_state = f"error: {e}"
    finally:
        con.close()
    return {"status": "ok" if db_state == "ok" else "degraded", "service": "AgriPredict Wheat Forecast ML API",
            "time_pkt": pkt_now_iso(), "database": db_state}


@app.get("/api/v1/market/latest")
def market_latest(market: Optional[str] = None, crop: Optional[str] = None):
    _check_scope(market, crop)
    out = _cached("latest", lambda: engine._latest_actual())
    days_since = (pkt_now().date() - date.fromisoformat(out["date"])).days
    label = engine.source_label(out.get("source_key"))
    return {"status": "OK", "market": "Layyah Mandi", "district": "Layyah", "crop": "Wheat", "date": out["date"],
            "price_40kg": out["price_40kg"], "unit": "PKR per 40 kg", "currency": "PKR", "source": label,
            "source_key": out.get("source_key"), "days_since_latest": days_since,
            "stale": bool(days_since > 7),
            "message": "Latest verified Layyah wheat wholesale (FQP) quote." if days_since <= 7 else "No newer verified quote yet; last known price shown with its original date."}


@app.get("/api/v1/market/history")
def market_history(limit: int = Query(default=365, ge=1, le=5000), start: Optional[str] = None, end: Optional[str] = None,
                   market: Optional[str] = None, crop: Optional[str] = None):
    _check_scope(market, crop)
    sql = ("SELECT obs_date AS date, price_40kg, min_40kg, max_40kg, quantity, source_key FROM daily_observations "
           "WHERE market_id=16 AND commodity_id=1 AND verification_status NOT LIKE 'flagged%'")
    params: list = []
    if start:
        sql += " AND obs_date >= ?"; params.append(start)
    if end:
        sql += " AND obs_date <= ?"; params.append(end)
    sql += " ORDER BY obs_date DESC LIMIT ?"; params.append(limit)
    df = db.query_df(sql, params)
    df = df.sort_values("date")
    df["date"] = df["date"].astype(str)
    df["source"] = df["source_key"].map(engine.source_label)
    df = df.astype(object).where(pd.notna(df), None)
    return {"status": "OK", "market": "Layyah Mandi", "crop": "Wheat", "unit": "PKR per 40 kg", "count": int(len(df)),
            "history": df.to_dict(orient="records")}


@app.get("/api/v1/forecast/{horizon:int}")
def forecast(horizon: int, market: Optional[str] = None, crop: Optional[str] = None):
    _check_scope(market, crop)
    if horizon not in (7, 30):
        raise HTTPException(status_code=400, detail={"status": "UNSUPPORTED_HORIZON", "message": "Only 7-day and 30-day forecasts are supported."})
    return _cached(f"forecast_{horizon}", lambda: engine.generate_forecast(horizon, save=False))


@app.get("/api/v1/forecast/summary")
def forecast_summary():
    return _cached("summary", engine.forecast_summary)


@app.get("/api/v1/model/info")
def model_info():
    active = PRODUCTION / "active_model.json"
    if not active.exists():
        raise ForecastError("MODEL_NOT_AVAILABLE", "No active production model. Run training first.")
    cfg = json.loads(active.read_text(encoding="utf-8"))
    card_path = METADATA / "production_model_card.json"
    card = json.loads(card_path.read_text(encoding="utf-8")) if card_path.exists() else None
    return {"status": "OK", "active_model": cfg, "model_card": card}


@app.get("/api/v1/data/quality")
def data_quality():
    con = db.connect()
    try:
        total = con.execute("SELECT COUNT(*) FROM daily_observations WHERE market_id=16 AND commodity_id=1").fetchone()[0]
        flagged = con.execute("SELECT COUNT(*) FROM daily_observations WHERE market_id=16 AND commodity_id=1 AND verification_status LIKE 'flagged%'").fetchone()[0]
        problems = con.execute("SELECT COUNT(*) FROM data_quality_problems").fetchone()[0]
        first_last = con.execute("SELECT MIN(obs_date), MAX(obs_date) FROM daily_observations WHERE market_id=16 AND commodity_id=1 AND verification_status NOT LIKE 'flagged%'").fetchone()
        recent_problems = [dict(r) for r in con.execute("SELECT obs_date, problem_type, description, severity FROM data_quality_problems ORDER BY id DESC LIMIT 20")]
    finally:
        con.close()
    coverage = json.loads((REPORTS / "Data" / "coverage_summary.json").read_text(encoding="utf-8")) if (REPORTS / "Data" / "coverage_summary.json").exists() else None
    return {"status": "OK", "market": "Layyah Mandi", "crop": "Wheat", "observations_total": total,
            "flagged_outliers": flagged, "data_quality_problems": problems,
            "first_valid_observation": first_last[0], "latest_valid_observation": first_last[1],
            "coverage_summary": coverage, "recent_problems": recent_problems}


@app.get("/api/v1/system/status")
def system_status():
    st = engine_status()
    return {"status": "OK", "time_pkt": pkt_now_iso(), "uptime_sec": round(time.time() - START_TIME, 1), "engine": st,
            "supported": {"crop": "Wheat", "market": "Layyah Mandi", "horizons_days": [7, 30], "unit": "PKR per 40 kg"}}


@app.post("/api/v1/admin/collect", dependencies=[Depends(_require_admin)])
def admin_collect(days: int = Query(default=7, ge=1, le=60)):
    from Machine_Learning.Automation.daily_update import collect_latest
    stats = collect_latest(days)
    _CACHE.clear()
    return {"status": "OK", "job": "collect", "lookback_days": days, "stats": stats}


@app.post("/api/v1/admin/retrain", dependencies=[Depends(_require_admin)])
def admin_retrain(force: bool = Query(default=True)):
    from Machine_Learning.Automation.daily_update import conditional_retrain
    from Machine_Learning.Monitoring.monitor import run_monitor
    mon = run_monitor()
    result = conditional_retrain(mon, force=force)
    _CACHE.clear()
    return {"status": "OK", "job": "retrain", "result": result}


@app.post("/api/v1/admin/validate", dependencies=[Depends(_require_admin)])
def admin_validate():
    from Machine_Learning.Monitoring.monitor import run_monitor
    result = run_monitor()
    return {"status": "OK", "job": "validate", "result": result}


@app.post("/api/v1/admin/rollback", dependencies=[Depends(_require_admin)])
def admin_rollback(tag: str = Query(..., min_length=2, max_length=80)):
    from Machine_Learning.Automation.daily_update import rollback
    result = rollback(tag)
    _CACHE.clear()
    return {"status": "OK", "job": "rollback", "result": result}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("Prediction_Service.app:app", host=API_HOST, port=API_PORT, reload=False)
